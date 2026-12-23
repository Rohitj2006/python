class Employee:
    
    companey_name = "Google"
    languages = "python" # this is an class attributes
    salary = "1200000"

    def getInfo():
       print(f"The language is {languages} . The salary is {sal}")
harry = Employee()
harry.languages = "java" # this is an instance attribute
print(harry.salary , harry.languages )

