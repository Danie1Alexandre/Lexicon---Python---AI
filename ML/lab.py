from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import sklearn
#from sklearn.model_selection import train_test_split

DATA =Path(__file__).parent
appartments =pd.read_csv(DATA/"apartments.csv")
churn = pd.read_csv(DATA/"churn.csv")

print(sklearn.__version__)
print(pd.__version__)


print("Head\n", appartments.head())
print("shape", appartments.shape)

print("describe\n", appartments.describe())

avg_price = appartments.groupby('district')['price_kr'].mean().sort_values(ascending=False)
print(avg_price)

# Use price_kr for Y, case we want to predict a price. 
#  X could be columns living area , number of rooms, location. Cause these three can affect the price.
#this is regression casue we looking for a number

# a) supervised, regression 
# b) supervised, classification
# c) unsupervised
# d) supervised, regression
# e) supervised, classification
# f) unsupervised

