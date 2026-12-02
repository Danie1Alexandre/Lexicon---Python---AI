from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import sklearn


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

plt.figure(figsize=(8,5))
plt.scatter(appartments["area_m2"], appartments['price_kr'], alpha = 0.6)

plt.xlabel("Area (m2)")
plt.ylabel("price (kr)")
plt.title("Apartment Price vs. Living Area")

plt.show()

# creat a model
from sklearn.linear_model import LinearRegression

x = appartments[["area_m2"]]
y = appartments["price_kr"]

model = LinearRegression()

model.fit(x,y)

print("coefficient:", model.coef_)
print("Intercept:", model.intercept_)

new_apartment = pd.DataFrame({"area_m2": [70]})
predict_price = model.predict(new_apartment)
print("Predicted price for 70 m2:", predict_price[0])


new_apartments = pd.DataFrame({"area_m2": [30,70,120]})
predict_price = model.predict(new_apartments)
print("Predicted price for 30,70 and 120 m²:", predict_price)

diff_30_70 = (predict_price[1] - predict_price[0]) / (70 -30)
diff_70_120 = (predict_price[2] - predict_price[1]) / (120 -70)


print("Price per extra m2 (30 -> 70):", diff_30_70)
print("Price per extra m2 (70 -> 120):", diff_30_70)
# price difference  bettwen 30 an 70 m2 is 38172.07858506912
#  that is the samme as the coefficient of 38172.07858507


#model 2
x = appartments[["area_m2", "distance_center_km"]]
y = appartments["price_kr"]

model_2 = LinearRegression()
model_2.fit(x,y)

appartments = pd.DataFrame({
    "area_m2":[70, 70],
    "distance_center_km": [1,8] 
})

prediction = model_2.predict(appartments)

print("70 m2, 1 km from center:", prediction[0])
print("70 m2, 8 km from center:", prediction[1])
print("Difference:", prediction[0] - prediction[1])




