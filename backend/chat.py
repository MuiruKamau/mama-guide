"""Talk to the agent in the terminal:  python backend/chat.py"""
import asyncio

from agent import Chat


async def main():
    chat = Chat("v3")
    print("Ask a pregnancy question. Type 'new' for a new chat or 'quit' to stop.")
    while True:
        message = input("\nYou: ").strip()
        if message.lower() == "quit":
            break
        if message.lower() == "new":
            chat = Chat("v3")
            print("(new chat)")
            continue
        if message:
            reply = await chat.ask(message)
            print(f"\n[{reply['urgency'].upper()}] {reply['answer']}")
            print(f"Sources used: {', '.join(reply['cited']) or 'none'}")


if __name__ == "__main__":
    asyncio.run(main())
