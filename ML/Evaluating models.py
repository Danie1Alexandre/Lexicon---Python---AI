from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split

DATA = __path__.parent
appartments =pd.read_csv(DATA/"apartments.csv")
churn = pd.read_csv(DATA/"churn.csv")
