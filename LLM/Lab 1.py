import ollama

MODEL = "llama3.2"


r = ollama.chat(MODEL, messages= [{"role": "user", "content": "Explain what a large language model is in two sentences"}])

print(r.message.content)

# A large language model is a type of artificial intelligence 
# (AI) designed to process and generate human-like language, 
# using complex algorithms and vast amounts of training data 
# to learn patterns and relationships in language. 
# These models can be trained on a wide range of texts, 
# including books, articles, and conversations, 
# and can then be used to perform tasks such as 
# language translation, text summarization, and response generation.
