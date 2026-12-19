
#include <stdio.h>
#include <string.h>

#define MAX 50

struct Student {
    int roll;
    char name[50];
    float marks;
};

struct Student students[MAX];
int count = 0;

void addStudent() {
    if (count >= MAX) {
        printf("Student database is full!\n");
        return;
    }

    printf("Enter Roll Number: ");
    scanf("%d", &students[count].roll);

    printf("Enter Student Name: ");
    scanf(" %[^\n]", students[count].name);

    printf("Enter Marks: ");
    scanf("%f", &students[count].marks);

    count++;
    printf("Student added successfully!\n");
}

void displayStudents() {
    int i;

    if (count == 0) {
        printf("No student records found.\n");
        return;
    }

    printf("\n--- Student Records ---\n");

    for (i = 0; i < count; i++) {
        printf("\nRoll Number: %d\n", students[i].roll);
        printf("Name: %s\n", students[i].name);
        printf("Marks: %.2f\n", students[i].marks);
    }
}

void searchStudent() {
    int roll, i, found = 0;

    printf("Enter Roll Number to search: ");
    scanf("%d", &roll);

    for (i = 0; i < count; i++) {
        if (students[i].roll == roll) {
            printf("\nStudent Found!\n");
            printf("Name: %s\n", students[i].name);
            printf("Marks: %.2f\n", students[i].marks);
            found = 1;
            break;
        }
    }

    if (!found) {
        printf("Student not found!\n");
    }
}

void calculateAverage() {
    int i;
    float total = 0;

    if (count == 0) {
        printf("No marks available.\n");
        return;
    }

    for (i = 0; i < count; i++) {
        total += students[i].marks;
    }

    printf("Average Marks: %.2f\n", total / count);
}

void showTopper() {
    int i, top = 0;

    if (count == 0) {
        printf("No students available.\n");
        return;
    }

    for (i = 1; i < count; i++) {
        if (students[i].marks > students[top].marks) {
            top = i;
        }
    }

    printf("\nTopper: %s\n", students[top].name);
    printf("Marks: %.2f\n", students[top].marks);
}

int main() {
    int choice;

    while (1) {
        printf("\n===== STUDENT MANAGEMENT SYSTEM =====\n");
        printf("1. Add Student\n");
        printf("2. Display Students\n");
        printf("3. Search Student\n");
        printf("4. Calculate Average\n");
        printf("5. Show Topper\n");
        printf("6. Exit\n");

        printf("Enter your choice: ");
        if (scanf("%d", &choice) != 1) {
            printf("Invalid input!\n");
            return 1;
        }

        switch (choice) {
            case 1:
                addStudent();
                break;

            case 2:
                displayStudents();
                break;

            case 3:
                searchStudent();
                break;

            case 4:
                calculateAverage();
                break;

            case 5:
                showTopper();
                break;

            case 6:
                printf("Thank you for using the system!\n");
                return 0;

            default:
                printf("Invalid choice! Try again.\n");
        }
    }

    return 0;
}
