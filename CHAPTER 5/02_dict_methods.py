marks = {
    "Rohit" : 96,
    "Kartik" : 56,
    "Shubham" : 18,
         0 : "Harry"
}
print(marks.items())#returns key value pair in the form of tuple

print(marks.keys())#returns key values

print(marks.values())#returns  values

(marks.update({"Shubham" : 25}))# update the dict 
print(marks)

print(marks.get("Harry2")) #prints None

# print(marks["Harry2"])#returns Error

print(len(marks))