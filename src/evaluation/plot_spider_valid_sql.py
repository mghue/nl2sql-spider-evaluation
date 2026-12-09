import matplotlib.pyplot as plt

settings = [
    "NT+None",
    "NT+Outlines",
    "NT+XGrammar",
    "T+None",
    "T+Outlines",
    "T+XGrammar",
]

valid_sql = [77.33, 47.33, 36.67, 70.67, 30.67, 32.67]
syntax_invalid = [0.67, 36.00, 27.33, 10.00, 48.00, 34.67]

plt.figure(figsize=(10, 5))
x = range(len(settings))
width = 0.38

plt.bar([i - width/2 for i in x], valid_sql, width=width, label="Valid SQL Rate")
plt.bar([i + width/2 for i in x], syntax_invalid, width=width, label="Syntax-Invalid Rate")

plt.xticks(list(x), settings, rotation=20)
plt.ylabel("Rate (%)")
plt.title("Spider Few-shot: Valid SQL vs Syntax-Invalid Rate")
plt.legend()
plt.tight_layout()
plt.savefig("output/spider_few_valid_sql_plot.png", dpi=200)
plt.show()

print("Saved plot to output/spider_few_valid_sql_plot.png")