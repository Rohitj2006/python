with open("poem.txt") as f :
    content = f.read()

with open("Poem_copy.txt" , "w") as f:
     f.write(content)