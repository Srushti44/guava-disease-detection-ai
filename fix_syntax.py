import os

def fix_escaped_quotes(root_dir):
    for root, dirs, files in os.walk(root_dir):
        for file in files:
            if file.endswith(".py"):
                path = os.path.join(root, file)
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Replace escaped quotes with regular quotes
                # Note: We are looking for the literal string \" in the file
                fixed_content = content.replace('\\"', '"')
                
                if fixed_content != content:
                    with open(path, 'w', encoding='utf-8') as f:
                        f.write(fixed_content)
                    print(f"Fixed: {path}")

if __name__ == "__main__":
    target = r"D:\machine learning project\guava_backend"
    fix_escaped_quotes(target)
