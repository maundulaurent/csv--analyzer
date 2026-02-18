def Greater():
    while True:
        try:
            a, b = map(float, input("Enter two numbers, comma separated: ").split(","))
            if a > b:
                print(f"The number {a} is greater than the number {b}")
            elif b > a:
                print(f"The number {b} is greater than the number {a}")
            else:
                print("The numbers are equal")
            break   # exit the loop if input was successful
        except ValueError:
            print("Wrong input! Please enter numbers like: 5, 10")
            print("Try again with a good input...\n")