import ollama

MODEL = "llama3.2"


# response  = ollama.chat(MODEL, messages= [
#         {
#         "role": "user", "content": 
#         "Explain what a large language model is in two sentences"
#         }
#     ]
# )

# print(r.message.content)

# A large language model is a type of artificial intelligence 
# (AI) designed to process and generate human-like language, 
# using complex algorithms and vast amounts of training data 
# to learn patterns and relationships in language. 
# These models can be trained on a wide range of texts, 
# including books, articles, and conversations, 
# and can then be used to perform tasks such as 
# language translation, text summarization, and response generation.
#-----------

# response  = ollama.chat(MODEL, 
#     messages= [
#         {
#         "role": "user", "content": 
#         "Explain what a large language model is in two sentences"
#         }
#     ]
# )

# answer = response.message.content
# print(answer)
# print("-" * 40)

# prompt_tokens = response.prompt_eval_count
# answer_tokens = response.eval_count
# word_count = len(answer.split())
# tokens_per_word = answer_tokens / word_count

# print(f"Prompt tokens: {prompt_tokens}")
# print(f"Answer tokens: {answer_tokens}")
# print(f"Answer words:  {word_count}")
# print(f"Tokens per word: {tokens_per_word:.2f}")

# Prompt tokens: 36
# Answer tokens: 82
# Answer words:  66
# Tokens per word: 1.24
#-----------

def ask(prompt, temperautre = 0.7):
    response =ollama.chat(
        MODEL,
        messages = [{"role": "user", "content": prompt}],
        options = {"temperautre": temperautre}
    )

    return response.message.content


#print(ask("Say hello in three different languages."))

# 1. Hello in English: Hello!
# 2. Hello in Spanish: Hola!
# 3. Hello in French: Bonjour!
#-----------

# prompt = "Suggest one name for a new bike shop. Answer with the name only"

# print("--- Temperature 0 ---")
# for i in range(3):
#     print(ask(prompt, 0))

# print("\n--- Temperature 1.5 ---")
# for i in range(3):
#     print(ask(prompt, 1.5))

# At Temperature 0, only the name "Pedal & Co." was suggested.
# # At some temperature, some variation was added, but not in all of them.

# --- Temperature 0 ---
# Pedal & Co.
# Pedal & Co.
# Pedal & Co.

# --- Temperature 1.5 ---
# Pedal & Co.
# GearHub
# Pedal & Co.

#-----------

# prompt = "My name is Alex."
# print(ask(prompt))

# prompt = "what is my name"
# print(ask(prompt))

# on first prompt the model greets you with the name
#on new prompt ,"I don't have any information about your name".
#model forgot the name cause " every call is separate".
#---------------------

# prompt = "What is the newest version of Python you know about?."
# print(ask(prompt))

# As of my knowledge cutoff in December 2023, 
# the latest version of Python is Python 3.11.0,
# Model was trained on old data.
#------------

prompt = "How many times does the letter r appear in the word strawberry?"
for i in range(3):
    print(f"Model attempt {i + 1}: {ask(prompt)}")

print("-" * 40)
print(f"Python exact count: {'strawberry'.count('r')}")

# Model attempt 1: The letter "r" appears 3 times in the word "strawberry".
# Model attempt 2: In the word "strawberry", the letter "r" appears twice.
# Model attempt 3: The letter "r" appears three times in the word "strawberry".
# ----------------------------------------
# Python exact count: 3

# The Model Makes Predictions, it's not actual counting
# The model sometimes makes wrong predictions.
# The cause is that the model sees tokens (pieces of words), 
# not single letters.
#---------

# When you send a message to a chatbot, 
# it first splits your words into small pieces called tokens. 
# Based on patterns it learned from its training data, 
# the model then predicts the most likely next token to follow your text.
# It repeats this step over and over, adding one piece at a time 
# until a complete answer is formed. 
# Finally, a setting called temperature 
# decides how creative or predictable those guesses can be.
#-------------

# I'm skipping exercise 10 because I don't want to download llama3.2:1b.
# Here is a short answer, anyway,
# a small chatbot will be less good for obvious reasons:less training data.
# A small chatbot will be faster, but only because it has less data,
# Or, more correctly, it is faster because fewer parameters to consider.


