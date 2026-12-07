import cmath
a , b , c = 5 , 4 , 3
discriminant = b ** 2 - 4 * a * c
root1 = (-b + cmath.sqrt(discriminant)) / ( 2 * a)
root2 = (-b - cmath.sqrt(discriminant)) / ( 2 * a)
print("Root 1 :" , root1)
print("Root 2 :" , root2)
