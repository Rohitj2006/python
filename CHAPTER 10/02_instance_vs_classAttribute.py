class Employee:
    
    companey_name = "Google"
    languages = "python" # this is an class attributes
    salary = "1200000"

harry = Employee()
harry.languages = "java" # this is an instance attribute
print(harry.salary , harry.languages )

