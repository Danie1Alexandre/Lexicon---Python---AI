from pathlib import Path
import ollama

MODEL = "llama3.2"
DATA = Path(__file__).parent

def ask(prompt, system=None, temperautre = 0.7):
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    
    messages.append({"role": "user", "content": prompt})
    response = ollama.chat(model=MODEL, messages= messages, options={"temperature": temperautre})
    return response.message.content

# print("--- Vague ---")
# print(ask("Write about bikes."))

# print("\n--- Specific ---")
# specific_prompt = (
#     "Give 3 short, practical tips for first-time winter bike commuters on staying safe. "
#     "Format as a numbered list, with one sentence per tip."
# )
# print(ask(specific_prompt))

# Specify three short tips. The answer becomes shorter. 
# When vague, the model brings in all kinds of information about bikes.
#--------------------

question = "Can I rent a bike for my 10-year-old?"

print("--- Without System Prompt ---")
print(ask(question))

system_prompt = (
    "You are a friendly support agent for Brightline Bikes, a bike rental shop. "
    "Answer in at most 2 sentences."
)

print("\n--- With System Prompt ---")
print(ask(question, system=system_prompt))

# Same as before, Specify  prompt. The answer becomes shorter. 
# Also, the model now knows who it's supposed to be (support agent for Brightline Bikes).



