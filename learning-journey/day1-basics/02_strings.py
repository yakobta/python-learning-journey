"""
Day 1: Working with Strings
"""

print("=" * 50)
print("🔤 STRING MANIPULATION")
print("=" * 50)

# Creating strings
greeting = "Hello"
name = "Yakob"
full_greeting = greeting + " " + name + "!"

print(f"Concatenation: {full_greeting}")

# String methods
text = "  Python is Awesome  "
print(f"\nOriginal: '{text}'")
print(f"Lowercase: '{text.lower()}'")
print(f"Uppercase: '{text.upper()}'")
print(f"Strip spaces: '{text.strip()}'")

# f-strings (modern way)
language = "Python"
version = 3.12
print(f"\n✨ I'm learning {language} version {version}")

# String slicing
word = "PROGRAMMING"
print(f"\n✂️ Slicing '{word}':")
print(f"First 3 letters: {word[:3]}")
print(f"Last 3 letters: {word[-3:]}")

print("\n✅ Day 1 - Strings Complete!")
