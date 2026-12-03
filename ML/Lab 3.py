from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

from sklearn.neural_network import MLPClassifier

DATA =Path(__file__).parent
churn = pd.read_csv(DATA/"churn.csv")
digits = load_digits()

print(digits.data.shape)
print(digits.target[:10])

plt.imshow(digits.images[9], cmap='Greys')
plt.show()



X_train, X_test, y_train, y_test = train_test_split(
    digits.data,
    digits.target,
    test_size=0.2,
    random_state=42,
    stratify=digits.target,
)

# note. clf =  classification 
clf = LogisticRegression(max_iter=5000)
clf.fit(X_train, y_train)

y_pred = clf.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
print(f"Baseline Accuracy: {accuracy:.4f}")

X_scaled = digits.data / 16.0

X_train, X_test, y_train, y_test = train_test_split(
    X_scaled,
    digits.target,
    test_size=0.2,
    random_state=42,
    stratify=digits.target,
)

mlp_model = MLPClassifier(
    hidden_layer_sizes=(50,),
    max_iter=1000,
    random_state=42,
)

mlp_model.fit(X_train, y_train)
y_pred = mlp_model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
print(f"Neural Network Accuracy: {accuracy:.4f}")

from sklearn.metrics import ConfusionMatrixDisplay, confusion_matrix

cm = confusion_matrix(y_test, y_pred)
print(cm)

X_train, X_test, y_train, y_test = train_test_split(
    X_scaled,
    digits.target,
    test_size=0.2,
    random_state=42,
    stratify=digits.target,
)

architectures = [(5,), (20,), (100,), (100, 50)]

for arch in architectures:
    model = MLPClassifier(hidden_layer_sizes=arch, max_iter=1000, random_state=42)
    model.fit(X_train, y_train)
    accuracy = accuracy_score(y_test, model.predict(X_test))
    print(f"hidden_layer_sizes={arch}: Accuracy = {accuracy:.4f}")

# more neurons did not creat better result, plateau around 20 nerouns (98%)