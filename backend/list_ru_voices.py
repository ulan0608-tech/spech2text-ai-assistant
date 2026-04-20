import asyncio
import edge_tts

async def main():
    voices = await edge_tts.VoicesManager.create()
    ru_voices = voices.find(Language="ru")
    for v in ru_voices:
        print(f"{v['ShortName']}|{v['Gender']}|{v['FriendlyName']}")

if __name__ == "__main__":
    asyncio.run(main())
