def word_stats(inp):
    text = inp["text"]
    return {"words": len(text.split()), "chars": len(text), "upper": text.upper()}
