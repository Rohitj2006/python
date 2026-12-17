letter = '''Dear <|Name|>,
              You are selected!
                 in <|Company|>
            <|Date|>'''
print(letter.replace("<|Name|>","Rohit").replace("<|Company|>","Google").replace("<|Date|>","01-01-2030"))