from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, recall_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from sklearn.neural_network import MLPClassifier

DATA =Path(__file__).parent
churn = pd.read_csv(DATA/"churn.csv")
digits = load_digits()

# print(digits.data.shape)
# print(digits.target[:10])

# plt.imshow(digits.images[9], cmap='Greys')
# plt.show()



# X_train, X_test, y_train, y_test = train_test_split(
#     digits.data,
#     digits.target,
#     test_size=0.2,
#     random_state=42,
#     stratify=digits.target,
# )

# note. clf =  classification 
# clf = LogisticRegression(max_iter=5000)
# clf.fit(X_train, y_train)

# y_pred = clf.predict(X_test)
# accuracy = accuracy_score(y_test, y_pred)
# print(f"Baseline Accuracy: {accuracy:.4f}")

# X_scaled = digits.data / 16.0

# X_train, X_test, y_train, y_test = train_test_split(
#     X_scaled,
#     digits.target,
#     test_size=0.2,
#     random_state=42,
#     stratify=digits.target,
# )

# mlp_model = MLPClassifier(
#     hidden_layer_sizes=(50,),
#     max_iter=1000,
#     random_state=42,
# )

# mlp_model.fit(X_train, y_train)
# y_pred = mlp_model.predict(X_test)
# accuracy = accuracy_score(y_test, y_pred)
# print(f"Neural Network Accuracy: {accuracy:.4f}")

# from sklearn.metrics import ConfusionMatrixDisplay, confusion_matrix

# cm = confusion_matrix(y_test, y_pred)
# print(cm)

# X_train, X_test, y_train, y_test = train_test_split(
#     X_scaled,
#     digits.target,
#     test_size=0.2,
#     random_state=42,
#     stratify=digits.target,
# )

# architectures = [(5,), (20,), (100,), (100, 50)]

# for arch in architectures:
#     model = MLPClassifier(hidden_layer_sizes=arch, max_iter=1000, random_state=42)
#     model.fit(X_train, y_train)
#     accuracy = accuracy_score(y_test, model.predict(X_test))
#     print(f"hidden_layer_sizes={arch}: Accuracy = {accuracy:.4f}")

# more neurons did not creat better result, plateau around 20 nerouns (98%)

#6

# mlp = MLPClassifier(hidden_layer_sizes=(50,), max_iter= 1000, random_state=42)
# mlp.fit(X_train, y_train)

# print(f"Epochs trained (mlp.n_iter_): {mlp.n_iter_}")

# plt.plot(mlp.loss_curve_)
# plt.plot(mlp.loss_curve_)
# plt.xlabel("epoch")
# plt.ylabel("loss")
# plt.title("Neural Network Training Loss Curve")
# plt.show()
# For every extra epoch, the model makes fewer mistakes until it reaches a plateau of improvement.

# import numpy as np

# y_pred = mlp.predict(X_test)

# wrong_prediction = np.where(y_pred != y_test)[0] 
# first_wrong = wrong_prediction[0]

# print(f"First wrong test index: {first_wrong}")
# print(f"Real digit: {y_test[first_wrong]}")
# print(f"Network's guess: {y_pred[first_wrong]}")

#8

# X = churn.drop(columns=["customer_id", "churned"])
# y = churn["churned"]

# X_train, X_test, y_train, y_test = train_test_split(
#     X,
#     y,
#     test_size=0.2,
#     random_state=42,
#     stratify=y
# )

# mlp = MLPClassifier(hidden_layer_sizes=(20,), max_iter=1000, random_state=42)
# mlp.fit(X_train, y_train)
# y_pred = mlp.predict(X_test)

# print("Without scaling:")
# print(f"Accuracy: {accuracy_score(y_test, y_pred):.4f}")
# print(f"Recall (churn=1): {recall_score(y_test, y_pred):.4f}")

# pipe = make_pipeline(
#     StandardScaler(),
#     MLPClassifier(hidden_layer_sizes=(20,), max_iter=1000, random_state=42),
# )
# pipe.fit(X_train, y_train)
# y_pred_scaled = pipe.predict(X_test)

# print("\nWith StandardScaler:")
# print(f"Accuracy: {accuracy_score(y_test, y_pred_scaled):.4f}")
# print(f"Recall (churn=1): {recall_score(y_test, y_pred_scaled):.4f}")

# print("Total actual churners in y_test:", y_test.sum())

# #9
# from sklearn.linear_model import LogisticRegression

# log_reg = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))
# log_reg.fit(X_train, y_train)
# y_pred_lr = log_reg.predict(X_test)

# print("Logistic Regression (with StandardScaler):")
# print(f"Accuracy: {accuracy_score(y_test, y_pred_lr):.4f}")
# print(f"Recall (churn=1): {recall_score(y_test, y_pred_lr):.4f}")

# In this case, Logistic Regression simply outperforms the neural network. It's not even a debate. 
# #Logistic Regression = Recall (churn=1): 0.2727 
# # Neural network  Recall (churn=1): 0.2424
# #Logistic Regression also allows you to see which specific features drive churn, 
# #while the neural network is a black box.

#10

from pathlib import Path
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DATA =Path(__file__).parent
apartments  = pd.read_csv(DATA/"apartments.csv")

target_col = 'price_kr' if 'price_kr' in apartments.columns else apartments.columns[-1]

X = pd.get_dummies(apartments.drop(columns=[target_col]), drop_first= True)
y =apartments[target_col]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

lin_reg = LinearRegression()
lin_reg.fit(X_train, y_train)
print(f"LinearRegression R2: {r2_score(y_test, lin_reg.predict(X_test)):.4f}")

mlp_pipe = make_pipeline(
    StandardScaler(),
    MLPRegressor(hidden_layer_sizes=(50, 50), max_iter=5000, random_state=42),
)
mlp_pipe.fit(X_train, y_train)
print(f"MLPRegressor R2 (scaled X): {r2_score(y_test, mlp_pipe.predict(X_test)):.4f}")

mlp_scaled_y = TransformedTargetRegressor(
    regressor=make_pipeline(
        StandardScaler(),
        MLPRegressor(hidden_layer_sizes=(50, 50), max_iter=5000, random_state=42),
    ),
    transformer=StandardScaler(),
)
mlp_scaled_y.fit(X_train, y_train)
print(f"MLPRegressor R2 (scaled X & y): {r2_score(y_test, mlp_scaled_y.predict(X_test)):.4f}")