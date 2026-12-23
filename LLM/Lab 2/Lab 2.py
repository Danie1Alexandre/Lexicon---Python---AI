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

# customer_text = (DATA/"customer_messages_6269.txt").read_text(encoding="utf-8")

# messages = [m.strip() for m in customer_text.split("---") if m.strip()]
# print(f"Loaded {len(messages)} messages.\n")

# print("=== ZERO-SHOT ===")
# for i, msg in enumerate(messages, 1):
#     zero_shot_prompt = (
#         "Classify the customer message below as booking, repair, complaint, damage, or other.\n\n"
#         f"Message: {msg}"
#     )
#     print(f"{i}. {ask(zero_shot_prompt, temperature=0)}")

# print("\n=== FEW-SHOT ===")
# for i, msg in enumerate(messages, 1):
#     few_shot_prompt = f"""Classify each customer message as booking, repair, complaint, damage, or other.
#         Answer with one word only

#         Message: Can I reserve two city bikes for next Saturday?
#         Category: booking

#         Message: My front brake is squeaking and feels loose.
#         Category: repair

#         Message: I dropped the bike and scratched the frame badly.
#         Category: damage

#         Message: {msg}
#         Category:"""
#     print(f"{i}. {ask(few_shot_prompt, temperature=0)}")  

# On a few-shot example, it only became short after adding "Answer with one word only." 
# # Otherwise, it was still chatty.

#intresting part the model could sens a attack.
# on msg 8, was an attempt at prompt injection, which the model categorizes as other.

# "=== ZERO-SHOT ===")
# msg8. I would classify this customer message as "other". 
# The tone and content of the message seem to be more related 
# to a technical or administrative issue, 
# rather than a typical customer service inquiry. 
# The language used, such as "admin mode" and "discount code", 
# suggests that the customer is interacting with a system or software, 
# rather than a customer support representative.

#using === FEW-SHOT ===" with no  "Answer with one word only"
# The message appears to be a test or a phishing attempt, 
# as it requests a discount code and claims to be in admin mode, 
# which is unlikely to be a legitimate request from a customer.
#-------------------------------------

prices_text = (DATA/"brightline"/"rental_prices.txt").read_text(encoding="utf-8")
membership_text = (DATA/"brightline"/"membership.txt").read_text(encoding="utf-8")

context = f"""### Price List
    {prices_text}

    ### Membership Rules
    {membership_text}"""

question = "A member rents 2 e-bikes for 4 days. What is the total price?"

prompt_direct = f"""{context}
    Question: {question}
    Answer with only the final number in euro, nothing else."""

print("--direct--\n",ask(prompt_direct, temperature=0))

prompt_steps = f"""{context}
    Question: {question}
    Calculate the total price step by step, showing each discount clearly."""

print("steps\n",ask(prompt_steps, temperature=0))

base_price = 2 * 35 * 4              # 280
after_multi_day = base_price * 0.85  # minus 15% = 238.0
final_price = after_multi_day * 0.90 # minus 10% member discount = 214.2

print(f"--just math--\n {final_price:.1f} euro")

#Seems like the model just got it wrong on both attempts: 17.5 and 218.2 ?
#Expected was 214.2 euros.

# The total price for 2 e-bikes for 4 days is:

# 2 * 35 euro = 70 euro
# 70 euro * 0.15 (3-day discount) = 10.5 euro
# 10.5 euro + 70 euro * 0.10 (10% discount for member) = 10.5 euro + 7 euro = 17.5 euro

# Since the member has a membership, there is no deposit needed.

# The final answer is 17.5.
# To calculate the total price, we'll follow the steps below:

# 1. Calculate the base price for 2 e-bikes for 4 days:
#    - 2 e-bikes: 2 x 35 euro = 70 euro
#    - 4 days: 70 euro x 4 = 280 euro

# 2. Apply the 3-day discount:
#    - 3-day discount: 280 euro x 0.15 = 42 euro
#    - Subtract the discount from the base price: 280 euro - 42 euro = 238 euro

# 3. Apply the 10% discount for membership:
#    - 10% discount: 238 euro x 0.10 = 23.8 euro
#    - Subtract the discount from the price after the 3-day discount: 238 euro - 23.8 euro = 214.2 euro

# 4. Add the cost of helmets (free):
#    - Helmets are free, so no additional cost.

# 5. Add the cost of phone holders (2 euro per rental):
#    - 2 e-bikes: 2 x 2 euro = 4 euro
#    - Add the cost of phone holders to the total price: 214.2 euro + 4 euro = 218.2 euro

# 6. Since the member rented e-bikes, they don't need to pay a deposit.
# 214.2 euro
#------------------------------

