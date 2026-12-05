import math
print("1. Area of circle : ")
print("2. Area of Rectangle : ")
print("3. Area of Square :")
choice=int(input("Enter your choice (1 - 3) :"))
if choice == 1:
    r = float(input("Enter radius of the circle : "))
    area = math.pi * r * r
    print(f"Area of circle : {area:.2f}")
elif choice == 2:
    l = float(input("Enter length of the rectangle :"))
    b = float(input("Enter breadth of the rectangle :"))
    area = l * b
    print(f"Area of the rectangle is :  {area:.2f} ")
elif choice == 3: 
    s = float(input("Enter side of the square :"))
    area = s * s   
    print(f"Area of the square : {area:.2f}")
else:
    print("Invalid choice!!")
