import os
import re
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# Set style
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.bbox'] = 'tight'

ART_DIR = "/home/rishit-bisoyi/.gemini/antigravity/brain/6f9d0453-0d4b-4dc4-b8c0-ff22ef9a25f7"
os.makedirs(ART_DIR, exist_ok=True)

def load_csv(f):
    try:
        return pd.read_csv(f, encoding='utf-8')
    except UnicodeDecodeError:
        return pd.read_csv(f, encoding='windows-1252')

deaths = load_csv('Deaths_by_Police_US.csv')
income = load_csv('Median_Household_Income_2015.csv')
hs = load_csv('Pct_Over_25_Completed_High_School.csv')
poverty = load_csv('Pct_People_Below_Poverty_Level.csv')
race = load_csv('Share_of_Race_By_City.csv')

# Clean census numeric columns
income['Median Income'] = pd.to_numeric(income['Median Income'], errors='coerce')
hs['percent_completed_hs'] = pd.to_numeric(hs['percent_completed_hs'], errors='coerce')
poverty['poverty_rate'] = pd.to_numeric(poverty['poverty_rate'], errors='coerce')
race_cols = ['share_white', 'share_black', 'share_native_american', 'share_asian', 'share_hispanic']
for col in race_cols:
    race[col] = pd.to_numeric(race[col], errors='coerce')

# Normalize city names for merging
def clean_city(name):
    if pd.isna(name):
        return ""
    name = str(name).strip()
    # Remove common census suffixes
    name = re.sub(r'\s+(city|CDP|town|village|borough|municipality|urban county|consolidated government|metro government|metropolitan government)$', '', name, flags=re.IGNORECASE)
    return name.strip().lower()

race = race.rename(columns={'Geographic area': 'Geographic Area'})
for df in [income, hs, poverty, race]:
    df['city_clean'] = df['City'].apply(clean_city)
    df['state_clean'] = df['Geographic Area'].str.strip().str.upper()

deaths['city_clean'] = deaths['city'].apply(clean_city)
deaths['state_clean'] = deaths['state'].str.strip().str.upper()
deaths['date_dt'] = pd.to_datetime(deaths['date'], format='%d/%m/%y')
deaths['year_month'] = deaths['date_dt'].dt.to_period('M')

# Merge census datasets at city level (deduplicating by taking mean if multiple entries)
inc_c = income.groupby(['state_clean', 'city_clean'], as_index=False)['Median Income'].mean()
hs_c = hs.groupby(['state_clean', 'city_clean'], as_index=False)['percent_completed_hs'].mean()
pov_c = poverty.groupby(['state_clean', 'city_clean'], as_index=False)['poverty_rate'].mean()
race_c = race.groupby(['state_clean', 'city_clean'], as_index=False)[race_cols].mean()

census_city = inc_c.merge(hs_c, on=['state_clean', 'city_clean'], how='outer') \
                   .merge(pov_c, on=['state_clean', 'city_clean'], how='outer') \
                   .merge(race_c, on=['state_clean', 'city_clean'], how='outer')

# Merge deaths with city census
deaths_merged = deaths.merge(census_city, on=['state_clean', 'city_clean'], how='left')
matched_pct = deaths_merged['poverty_rate'].notna().mean() * 100
print(f"City-level match rate: {matched_pct:.1f}% ({deaths_merged['poverty_rate'].notna().sum()}/{len(deaths)})")

# State-level aggregation
state_deaths = deaths.groupby('state_clean').size().reset_index(name='shootings')
state_census = census_city.groupby('state_clean', as_index=False).agg({
    'Median Income': 'mean',
    'percent_completed_hs': 'mean',
    'poverty_rate': 'mean',
    'share_white': 'mean',
    'share_black': 'mean',
    'share_hispanic': 'mean',
    'share_asian': 'mean',
    'share_native_american': 'mean'
})
state_df = state_deaths.merge(state_census, on='state_clean', how='inner')

print("\n--- STATE-LEVEL CORRELATIONS WITH TOTAL SHOOTINGS ---")
for col in ['Median Income', 'percent_completed_hs', 'poverty_rate', 'share_white', 'share_black', 'share_hispanic']:
    valid = state_df[['shootings', col]].dropna()
    r, p = stats.pearsonr(valid['shootings'], valid[col])
    print(f"  {col}: r = {r:.3f}, p = {p:.4f}")

# City-level comparison: cities with >=1 shooting vs cities with 0 shootings
city_counts = deaths.groupby(['state_clean', 'city_clean']).size().reset_index(name='shootings')
city_df = census_city.merge(city_counts, on=['state_clean', 'city_clean'], how='left')
city_df['shootings'] = city_df['shootings'].fillna(0)
city_df['has_shooting'] = city_df['shootings'] > 0

print("\n--- CITY-LEVEL COMPARISON (Cities with Shootings vs Without) ---")
for col in ['Median Income', 'percent_completed_hs', 'poverty_rate', 'share_white', 'share_black', 'share_hispanic']:
    g1 = city_df[city_df['has_shooting']][col].dropna()
    g0 = city_df[~city_df['has_shooting']][col].dropna()
    t_stat, p_val = stats.ttest_ind(g1, g0, equal_var=False)
    print(f"  {col}: Shooting cities mean={g1.mean():.2f}, Non-shooting={g0.mean():.2f}, p={p_val:.4e}")

# --- FIGURE 1: Demographics & Circumstances ---
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Left: Race in shootings vs Census city average
race_map = {'W': 'White', 'B': 'Black', 'H': 'Hispanic', 'A': 'Asian', 'N': 'Native American'}
known_race = deaths[deaths['race'].isin(race_map.keys())]['race'].map(race_map).value_counts(normalize=True) * 100
census_race_avg = pd.Series({
    'White': census_city['share_white'].mean(),
    'Black': census_city['share_black'].mean(),
    'Hispanic': census_city['share_hispanic'].mean(),
    'Asian': census_city['share_asian'].mean(),
    'Native American': census_city['share_native_american'].mean()
})
comp_df = pd.DataFrame({'Fatal Shootings (%)': known_race, 'US City Avg (%)': census_race_avg}).loc[['White', 'Black', 'Hispanic', 'Asian', 'Native American']]
comp_df.plot(kind='bar', ax=axes[0], color=['#d95f02', '#7570b3'])
axes[0].set_title('Victim Race vs. Average US City Demographics', fontsize=12, fontweight='bold')
axes[0].set_ylabel('Percentage (%)')
axes[0].tick_params(axis='x', rotation=25)
axes[0].legend(frameon=True)

# Right: Top Armed Categories
top_armed = deaths['armed'].fillna('unknown').value_counts().head(7)
sns.barplot(x=top_armed.values, y=top_armed.index, ax=axes[1], palette='viridis')
axes[1].set_title('Top 7 Armed Status Categories', fontsize=12, fontweight='bold')
axes[1].set_xlabel('Number of Fatal Shootings')
axes[1].set_ylabel('')

plt.tight_layout()
plt.savefig(os.path.join(ART_DIR, 'fig1_demographics_and_circumstances.png'))
plt.close()

# --- FIGURE 2: Temporal Trends ---
monthly = deaths.groupby('year_month').size()
monthly.index = monthly.index.to_timestamp()
fig, ax = plt.subplots(figsize=(12, 4.5))
ax.plot(monthly.index, monthly.values, marker='o', linewidth=2, color='#1b9e77', label='Monthly Shootings')
z = np.polyfit(np.arange(len(monthly)), monthly.values, 1)
p = np.poly1d(z)
ax.plot(monthly.index, p(np.arange(len(monthly))), linestyle='--', color='#d95f02', linewidth=2, label=f'Trendline (slope={z[0]:.2f}/mo)')
ax.set_title('Monthly Fatal Police Shootings in the US (Jan 2015 – Jul 2017)', fontsize=13, fontweight='bold')
ax.set_ylabel('Number of Fatal Shootings')
ax.set_xlabel('Date')
ax.legend()
plt.tight_layout()
plt.savefig(os.path.join(ART_DIR, 'fig2_temporal_trends.png'))
plt.close()

# --- FIGURE 3: State-Level Socioeconomic Correlations ---
fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
for ax, col, xlabel in zip(
    axes,
    ['poverty_rate', 'Median Income', 'percent_completed_hs'],
    ['Mean Poverty Rate (%)', 'Mean Median Household Income ($)', 'Mean High School Completion (%)']
):
    sns.regplot(data=state_df, x=col, y='shootings', ax=ax, scatter_kws={'alpha':0.7, 's':45}, line_kws={'color':'#d95f02'})
    ax.set_xlabel(xlabel)
    ax.set_ylabel('Total Fatal Shootings')
    ax.set_title(f'Shootings vs. {xlabel.split(" (")[0]}', fontsize=11, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(ART_DIR, 'fig3_state_socioeconomic.png'))
plt.close()

# --- FIGURE 4: City-Level Comparison ---
fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
for ax, col, title in zip(
    axes,
    ['poverty_rate', 'Median Income', 'percent_completed_hs'],
    ['Poverty Rate (%)', 'Median Household Income ($)', 'HS Completion Rate (%)']
):
    sns.boxplot(data=city_df, x='has_shooting', y=col, ax=ax, palette=['#8da0cb', '#fc8d62'], showfliers=False)
    ax.set_xticklabels(['No Shootings', '≥1 Shooting'])
    ax.set_xlabel('')
    ax.set_ylabel(title)
    ax.set_title(title, fontsize=11, fontweight='bold')
plt.suptitle('Socioeconomic Profile: Cities With vs. Without Fatal Police Shootings', fontsize=13, fontweight='bold', y=1.03)
plt.tight_layout()
plt.savefig(os.path.join(ART_DIR, 'fig4_city_level_analysis.png'))
plt.close()

print("\nAll figures saved successfully.")
