# FICHIER VOLONTAIREMENT MAUVAIS — NE PAS CORRIGER DIRECTEMENT.
# Votre travail consiste d'abord à diagnostiquer les problèmes, puis à
# construire une version propre dans sales_processing.py.

import pandas as pd, os
from pathlib import Path
import pandas as pd
import sys

base_dir=Path.cwd()
max_discount=1.0
DefaultCountry="Unknown"
required_columns=["order_id","order_date","product_category","quantity","unit_price","discount","customer_country","is_priority"]

class salesreport:
 def __init__(self,Data):
  self.Data=Data
 def GetTotal(self):
  return self.Data["revenue"].sum()
 def HasData(self):
  if len(self.Data)>0: return True
  else: return False

def LoadData(p):
 df=pd.read_csv(p)
 return df

def _CheckColumns(df):
 if set(required_columns).issubset(df.columns)==False: raise ValueError("missing columns")
 return True

def ProcessSales(df,show=True):
 tmp=df.copy()
 tmp=tmp.drop_duplicates()
 tmp["order_date"]=pd.to_datetime(tmp["order_date"],errors="coerce")
 tmp["quantity"]=pd.to_numeric(tmp["quantity"],errors="coerce")
 tmp["unit_price"]=pd.to_numeric(tmp["unit_price"],errors="coerce")
 tmp["discount"]=pd.to_numeric(tmp["discount"],errors="coerce").fillna(0)
 tmp["customer_country"]=tmp["customer_country"].fillna(DefaultCountry)
 tmp=tmp.dropna(subset=["order_date","quantity","unit_price"])
 tmp=tmp[(tmp["quantity"]>0)&(tmp["unit_price"]>=0)]
 tmp=tmp[(tmp["discount"]>=0)&(tmp["discount"]<=max_discount)]
 tmp["quantity"]=tmp["quantity"].astype(int)
 tmp["revenue"]=tmp["quantity"]*tmp["unit_price"]*(1-tmp["discount"])
 if show==True: print("Revenue =",tmp["revenue"].sum())
 return tmp

def MakeSummary(df):
 x=df.groupby("product_category",as_index=False).agg(total_revenue=("revenue","sum"),order_count=("order_id","nunique"),total_quantity=("quantity","sum"))
 x=x.sort_values("total_revenue",ascending=False)
 return x

def SaveData(df,p):
 if p != None:
  Path(p).parent.mkdir(parents=True,exist_ok=True)
  df.to_csv(p,index=False)

def HasPriority(df):
 if len(df[df["is_priority"]=="True"])>0:
  return True
 else:
  return False

def TypeCheck(x):
 if type(x)==str:
  return "text"
 return "other"

doubleRevenue = lambda x: x*2

def ApplyDiscount(price,discount = 0.0):
 return price*(1-discount)

def CompareValues(a,b):
 if a==b:
  return True
 return False

def BuildLabel(category,country):
 return category+" - "+country

def GetFirstCategory(df):
 return df ["product_category"] [0]

def PrintSummary(df):
 print ("Rows:",len(df))
 print("Columns:" ,len(df.columns))

def main():
 p=base_dir/"data"/"sales_data.csv"
 out=base_dir/"output"/"sales_summary.csv"
 df=LoadData(p)
 _CheckColumns(df)
 df2=ProcessSales(df)
 res=MakeSummary(df2)
 SaveData(res,out)
 r=salesreport(df2)
 print("TOTAL",r.GetTotal())
 print("PRIORITY",HasPriority(df2))
 return res