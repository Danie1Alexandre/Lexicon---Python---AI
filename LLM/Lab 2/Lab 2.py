from pathlib import Path
import ollama

MODEL = "llama3.2"
DATA = Path(__file__).parent

def ask(prompt, system=None, temperature = 0.7):
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    
    messages.append({"role": "user", "content": prompt})
    response = ollama.chat(model=MODEL, messages= messages, options={"temperature": temperature})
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

# question = "Can I rent a bike for my 10-year-old?"

# print("--- Without System Prompt ---")
# print(ask(question))

# system_prompt = (
#     "You are a friendly support agent for Brightline Bikes, a bike rental shop. "
#     "Answer in at most 2 sentences."
# )

# print("\n--- With System Prompt ---")
# print(ask(question, system=system_prompt))

# Same as before, Specify  prompt. The answer becomes shorter. 
# Also, the model now knows who it's supposed to be (support agent for Brightline Bikes).
#-------------------------------

prices_text = (DATA / "brightline" / "rental_prices.txt").read_text(encoding="utf-8")

system_prompt = (
    "You are a friendly support agent for Brightline Bikes, a bike rental shop. "
    "Answer in at most 2 sentences."
)

# prompt = f"""Answer the customer's question using ONLY the price list below.

# ###
# {prices_text}
# ###

# Question: How much does an e-bike cost for 3 days?"""

# print(ask(prompt, system=system_prompt))
# For 3 days, the original price of the e-bike would be 35 euro per day, totaling 35 * 3 = 105 euro. 
# However, as rentals of 3 days or more qualify for a 15% discount, 
# the total price would be 105  - (105 * 0.15) = 89.25 euro.
#-----------------------------------

# prompt_a = f"""List the four bike types from the price list below as a bullet list. Include nothing else.
# ###
# {prices_text}
# ###"""
# print("--- a) Bullet list ---")
# print(ask(prompt_a,system=system_prompt, temperature=0))

# prompt_b = f"""Create a Markdown table with columns Bike Type and Price per Day using the price list below. Include nothing else.
# ###
# {prices_text}
# ###"""
# print("\n--- b) Markdown table ---")
# print(ask(prompt_b,system=system_prompt, temperature=0))


# prompt_c = f"""What is the cheapest bike type in the price list below? Answer with only one word.
# ###
# {prices_text}
# ###"""
# print("\n--- c) One word ---")
# print(ask(prompt_c,system=system_prompt, temperature=0))

# --- a) Bullet list ---
# • City bike
# • E-bike
# • Cargo bike
# • Kids bike

# --- b) Markdown table ---
# | Bike Type | Price per Day |
# | --- | --- |
# | City bike | 15 |
# | E-bike | 35 |
# | Cargo bike | 45 |
# | Kids bike | 8 |

# --- c) One word ---
# Kids
#-------------------------------------------------------------

