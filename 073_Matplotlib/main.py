import pandas as pd
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt

df=pd.read_csv('73_Matplotlib/QueryResults.csv',names=["Date","Tag","Posts"],header=0)
print(df.head())
print(df.tail())

print(df.shape)

print(df.count())

print(df.groupby('Tag').sum())
print(df.groupby('Tag').count())

print(pd.to_datetime(df.Date[1]))
print(type(pd.to_datetime(df.Date[1])))

df.Date=pd.to_datetime(df.Date)
print(df.head())

reshaped_df = df.pivot(index='Date', columns='Tag', values='Posts')
print(reshaped_df.head())
reshaped_df=reshaped_df.fillna(0)
print(reshaped_df.head())

roll_df = reshaped_df.rolling(window=6).mean()

plt.figure(figsize=(16,10))
plt.xlabel('Date', fontsize=14)
plt.ylabel('Number of Posts', fontsize=14)
plt.ylim(0, 35000)

#plt.plot(reshaped_df.index,reshaped_df.c)
#plt.plot(reshaped_df.index,reshaped_df.java)
#for column in reshaped_df.columns:
    #plt.plot(reshaped_df.index, reshaped_df[column], label=column)

for column in roll_df.columns:
    plt.plot(roll_df.index, roll_df[column], label=column)

plt.legend(fontsize=16)
plt.show()