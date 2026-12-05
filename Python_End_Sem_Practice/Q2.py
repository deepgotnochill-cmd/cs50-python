limit = int(input("Enter the upper limit for the Fibonacci series :"))
a , b = 0 , 1
print("Fibonacci Series:", end = " ")
while a <= limit:
    print(a, end = " ")
    a,b = b , a+b
    