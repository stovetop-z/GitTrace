#ifndef GITTRACE_GEMMA_CLIENT_H
#define GITTRACE_GEMMA_CLIENT_H

#include <string>

// Transforms a developer question into a short code-like retrieval query using
// an Ollama-compatible chat endpoint. Only the question is sent to the model.
class GemmaClient {
public:
    GemmaClient(std::string endpoint, std::string model);
    bool transform(const std::string& question, std::string& result, std::string& error) const;
private:
    std::string endpoint_;
    std::string model_;
};
#endif
