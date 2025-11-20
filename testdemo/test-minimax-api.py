from openai import OpenAI

client = OpenAI(
  base_url="https://api.minimaxi.com/v1", 
  api_key="eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJHcm91cE5hbWUiOiJFcmljaCIsIlVzZXJOYW1lIjoiRXJpY2giLCJBY2NvdW50IjoiIiwiU3ViamVjdElEIjoiMTg0OTgwNzQ2ODg5NzUwNTY2MyIsIlBob25lIjoiMTgxMzQwNjEyMTQiLCJHcm91cElEIjoiMTg0OTgwNzQ2ODg4NDkyMjgxNiIsIlBhZ2VOYW1lIjoiIiwiTWFpbCI6IiIsIkNyZWF0ZVRpbWUiOiIyMDI1LTExLTEwIDIyOjA4OjUwIiwiVG9rZW5UeXBlIjoxLCJpc3MiOiJtaW5pbWF4In0.oP4Rgzqj-pp8or0bUoR0iG9jvp8qCPou181Lm1ZrmC5MzL0EimIQ0WVRYF6Bf2RobTdoLSNkwn4L2Mj27QYPl2ZDqlvO3zxK9FhCLBxYQ6wYZHWc1ydPT3UnxWS-jD1I1qeEjOsaZ2oSHr9OoYbxJ5MJMmJbdzMUIGxOG5yVNS4AQ_iOzKeTm-RO0mHsh4fzxGmNIsHrEu1GikKS6L78BR50yOUpCvGoveEZCG-axH4oJ5pepQPvUY3Kg2RWXeUW-yBxRJdgI2mHSYkVNTT_DJZsDEft0wtTpcwPg6Q6NRMbBY5E_JcRXtHgqMYodYzjxE7Z-hCMRvKYk8qe4ta3LA"
)

response = client.chat.completions.create(
    model="MiniMax-M2",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "你好，介绍一下你自己"},
    ],
    # 设置 reasoning_split=True 将思考内容分离到 reasoning_details 字段
    extra_body={"reasoning_split": True},
)

print(f"Thinking:\n{response.choices[0].message.reasoning_details[0]['text']}\n")
print(f"Text:\n{response.choices[0].message.content}\n")