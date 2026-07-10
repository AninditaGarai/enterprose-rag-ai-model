import asyncio
import requests
import json

async def test_chat():
    # Login as admin
    login_url = "http://localhost:8000/auth/login"
    login_data = {
        "username": "admin@example.com",
        "password": "adminpass123"
    }
    
    try:
        login_response = requests.post(login_url, data=login_data)
        print(f"Login Status: {login_response.status_code}")
        if login_response.status_code == 200:
            token_data = login_response.json()
            access_token = token_data.get("access_token")
            print(f"Got access token: {access_token[:50]}...")
            
            # Test query with document
            headers = {"Authorization": f"Bearer {access_token}"}
            query_url = "http://localhost:8000/query"
            query_data = {
                "query": "What is this document about?",
                "document_ids": [1]
            }
            
            query_response = requests.post(query_url, json=query_data, headers=headers)
            print(f"\nQuery Status: {query_response.status_code}")
            print(f"Query Response: {json.dumps(query_response.json(), indent=2)}")
        else:
            print(f"Login failed: {login_response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_chat())
