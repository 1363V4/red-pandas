import pandas as pd
from random import randint

df = pd.read_csv('input.csv')

# df['user_id'][0] = 69

df.loc[0, 'user_id'] = randint(60, 70)

print(df)

df.to_csv('input.csv', index=False)
# df.to_csv('input.csv')

fdf = df[df['user_name'] == "Jojo"]
print(fdf)
fdf = df.query("user_name == 'Jojo'")
print(fdf)
