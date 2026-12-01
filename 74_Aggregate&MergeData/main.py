import pandas as pd
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt

colors=pd.read_csv("74_Aggregate&MergeData/colors.csv")
print(colors.head())

sets=pd.read_csv("74_Aggregate&MergeData/sets.csv")
print(sets.sort_values('year').head())

print(sets[sets['year']==1949])

print(sets.sort_values('num_parts',ascending=False).head())

sets_by_year=sets.groupby('year').count()
#plt.plot(sets_by_year.index, sets_by_year.set_num)
#plt.plot(sets_by_year.index[:-2], sets_by_year.set_num[:-2])
#plt.show()

themes_by_year = sets.groupby('year').agg({'theme_id': pd.Series.nunique})
themes_by_year.rename(columns = {'theme_id':'nr_themes'}, inplace = True)
#themes_by_year.head()

ax1 = plt.gca()
ax2 = ax1.twinx()

ax1.plot(sets_by_year.index[:-2], sets_by_year.set_num[:-2], color='g')
ax2.plot(themes_by_year.index[:-2], themes_by_year.nr_themes[:-2], 'b')

ax1.set_xlabel('Year')
ax1.set_ylabel('Number of Sets', color='green')
ax2.set_ylabel('Number of Themes', color='blue')

plt.show()