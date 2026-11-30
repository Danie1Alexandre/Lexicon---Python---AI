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