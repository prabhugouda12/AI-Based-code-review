def addition(a, b):
    return a + b


def subtraction(a, b):
    return a - b


def multiplication(a, b):
    return a * b


def division(a, b):
    if b == 0:
        return "Error! Division by zero is not allowed."
    return a / b


def modulus(a, b):
    if b == 0:
        return "Error! Modulus by zero is not allowed."
    return a % b


def power(a, b):
    return a ** b


def calculator():
    while True:
        print("\n==========================")
        print("      PYTHON CALCULATOR")
        print("==========================")

        print("1. Addition")
        print("2. Subtraction")
        print("3. Multiplication")
        print("4. Division")
        print("5. Modulus")
        print("6. Power")
        print("7. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "7":
            print("Thank you for using calculator!")
            break

        if choice not in ["1", "2", "3", "4", "5", "6"]:
            print("Invalid choice! Please try again.")
            continue

        try:
            num1 = float(input("Enter first number: "))
            num2 = float(input("Enter second number: "))

            if choice == "1":
                result = addition(num1, num2)

            elif choice == "2":
                result = subtraction(num1, num2)

            elif choice == "3":
                result = multiplication(num1, num2)

            elif choice == "4":
                result = division(num1, num2)

            elif choice == "5":
                result = modulus(num1, num2)

            elif choice == "6":
                result = power(num1, num2)

            print("\n--------------------------")
            print("Result:", result)
            print("--------------------------")

        except ValueError:
            print("Invalid input! Please enter numbers.")

        except OverflowError:
            print("Error! Result is too large.")


if __name__ == "__main__":
    calculator()