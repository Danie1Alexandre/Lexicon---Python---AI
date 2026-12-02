from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression

DATA =Path(__file__).parent
appartments =pd.read_csv(DATA/"apartments.csv")
churn = pd.read_csv(DATA/"churn.csv")


y = appartments['price_kr']
x = appartments.drop(columns=['price_kr'])

x =pd.get_dummies(x, columns=['district'], dtype=int)

print(x.columns)

X_train, X_test, y_train, y_test = train_test_split(x,y, test_size= 0.2, random_state= 42)

print(len(X_train))
print(len(X_test))

model = LinearRegression()
model.fit(X_train,y_train)

score= model.score(X_test,y_test)
print(score)

coefficients = pd.Series(model.coef_, index=x.columns)
print(coefficients)

new_data ={col: 0 for col in x.columns }

new_data.update({
    'area_m2': 65,
    'rooms': 3,
    'floor': 2,
    'year_built': 1995,
    'distance_center_km': 1.8,
    'balcony': 1,
    'monthly_fee_kr': 3500,
    'district_Luthagen': 1
})

new_apartment = pd.DataFrame([new_data])[x.columns]

predicted_price = model.predict(new_apartment)[0]
print(f"{predicted_price:,.0f} kr")

#6 webshop
print(churn['churned'].value_counts())

from sklearn.linear_model import LogisticRegression

y = churn['churned']
x = churn.drop(columns=['customer_id', 'churned'])

X_train, X_test, y_train, y_test = train_test_split(
    x,y, test_size= 0.2, 
    random_state= 42,
    stratify= y)

C_model = LogisticRegression(max_iter=1000)
C_model.fit(X_train, y_train)

accuracy = C_model.score(X_test, y_test)
print(accuracy)


probabilities = C_model.predict_proba(X_test[:5])
predictions  = C_model.predict(X_test[:5])

for probabilities, predictions in zip(probabilities, predictions):
    print(f"Probabilities: {probabilities.round(3)} -> Prediction: {predictions}")


from sklearn.tree import DecisionTreeClassifier

tree = DecisionTreeClassifier(max_depth=3, random_state=42)
tree.fit(X_test, y_test)

tree_acc = tree.score(X_test, y_test)

print(f"Logistic Regression accuracy: {accuracy:.3f}")
print(f"Decision Tree accuracy:       {tree_acc:.3f}")