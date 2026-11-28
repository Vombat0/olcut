"""Debug script for from_pandas_df"""
import pandas as pd
from data.dataset import from_pandas_df

df = pd.DataFrame({'miktar': ['100,5', '200,3'], 'category': ['A', 'B']})
ds = from_pandas_df(df, source_name='test')
print('Column 0 dtype:', ds.columns[0].dtype)
print('Column 1 dtype:', ds.columns[1].dtype)