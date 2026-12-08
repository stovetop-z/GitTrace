#include "gemma_client.h"

#include <curl/curl.h>
#include <nlohmann/json.hpp>

#include <algorithm>
#include <cctype>
#include <memory>
#include <string>
#include <utility>

namespace {
std::size_t append_response(char* data, std::size_t size, std::size_t count, void* output)
{
    const std::size_t bytes = size * count;
    auto& response = *static_cast<std::string*>(output);
    // Refuse unbounded responses from an endpoint that is not behaving correctly.
    if (bytes > 1024 * 1024 || response.size() > 1024 * 1024 - bytes) return 0;
    response.append(data, bytes);
    return bytes;
}

std::string trim(std::string value)
{
    const auto is_space = [](unsigned char c) { return std::isspace(c) != 0; };
    auto first = std::find_if_not(value.begin(), value.end(), is_space);
    auto last = std::find_if_not(value.rbegin(), value.rend(), is_space).base();
    return first < last ? std::string(first, last) : std::string();
}
}

GemmaClient::GemmaClient(std::string endpoint, std::string model)
    : endpoint_(std::move(endpoint)), model_(std::move(model)) {}

bool GemmaClient::transform(const std::string& question, std::string& result, std::string& error) const
{
    result.clear();
    error.clear();
    static const CURLcode initialized = curl_global_init(CURL_GLOBAL_DEFAULT);
    if (initialized != CURLE_OK) { error = curl_easy_strerror(initialized); return false; }

    using nlohmann::json;
    const json request = {
        {"model", model_},
        {"messages", json::array({
            {{"role", "system"}, {"content", "Rewrite the developer's search question as a concise code-like search sketch. Use pseudocode or short function signatures and relevant identifiers; preserve the question's intent and specific names. Do not invent repository-specific facts or implementation constants. Output only the sketch, with no explanation or Markdown fences."}},
            {{"role", "user"}, {"content", question}}
        })},
        {"stream", false}, {"think", false},
        {"options", {{"num_predict", 160}, {"num_ctx", 2048}}}
    };
    const std::string payload = request.dump(-1, ' ', false, json::error_handler_t::replace);
    std::string response;
    std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> curl(curl_easy_init(), curl_easy_cleanup);
    if (!curl) { error = "could not create HTTP client"; return false; }
    std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> headers(
        curl_slist_append(nullptr, "Content-Type: application/json"), curl_slist_free_all);
    if (!headers) { error = "could not allocate HTTP headers"; return false; }
    curl_easy_setopt(curl.get(), CURLOPT_URL, endpoint_.c_str());
    curl_easy_setopt(curl.get(), CURLOPT_HTTPHEADER, headers.get());
    curl_easy_setopt(curl.get(), CURLOPT_POST, 1L);
    curl_easy_setopt(curl.get(), CURLOPT_POSTFIELDS, payload.data());
    curl_easy_setopt(curl.get(), CURLOPT_POSTFIELDSIZE_LARGE, static_cast<curl_off_t>(payload.size()));
    curl_easy_setopt(curl.get(), CURLOPT_WRITEFUNCTION, append_response);
    curl_easy_setopt(curl.get(), CURLOPT_WRITEDATA, &response);
    curl_easy_setopt(curl.get(), CURLOPT_CONNECTTIMEOUT_MS, 1500L);
    curl_easy_setopt(curl.get(), CURLOPT_TIMEOUT_MS, 120000L);
    curl_easy_setopt(curl.get(), CURLOPT_NOSIGNAL, 1L);
    const CURLcode status = curl_easy_perform(curl.get());
    if (status != CURLE_OK) { error = curl_easy_strerror(status); return false; }
    long http_status = 0;
    curl_easy_getinfo(curl.get(), CURLINFO_RESPONSE_CODE, &http_status);
    if (http_status < 200 || http_status >= 300) {
        error = "Gemma service returned HTTP " + std::to_string(http_status);
        try {
            auto document = json::parse(response);
            if (document.contains("error") && document["error"].is_string())
                error += ": " + document["error"].get<std::string>();
        } catch (const json::exception&) {}
        return false;
    }
    try {
        auto document = json::parse(response);
        result = trim(document.at("message").at("content").get<std::string>());
        if (result.empty()) { error = "Gemma returned an empty search sketch"; return false; }
        if (result.size() > 16000) { result.clear(); error = "Gemma search sketch was too long"; return false; }
    } catch (const json::exception& exception) {
        error = std::string("invalid Gemma response: ") + exception.what();
        return false;
    }
    return true;
}
