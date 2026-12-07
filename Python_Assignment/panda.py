import pandas as pd  
data = {"Name": ["Asha" , "Ravi" , "Mina" , "Kabir" , "Tara"],
"Age" : [18 , 19 , 18 , 20 ,19],
"Course" : ["BA" , "BCOM" , "BA" , "Bsc" , "BCom"],
"City" : ["Delhi" , "Noida" , "Delhi" , "Gurugram", "Delhi"],
"Marks": [82,76,91,68,87]
}
df = pd.DataFrame(data)
print(df)

print(df.iloc[:, :3])
