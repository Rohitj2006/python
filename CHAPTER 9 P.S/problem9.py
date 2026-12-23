with open("poem.txt") as f :
    content1 = f.read()

with open("Poem_copy.txt") as f:
     content2 = f.read()

if(content1 == content2):
     print("the files are identical")
else:
     print("The files are not identical")