# test_final_comprehensive.py
import requests
import time
from blockchain_final import Wallet

print("=== COMPREHENSIVE BLOCKCHAIN TEST ===")

# Create multiple wallets
sender = Wallet()
receiver = Wallet()
miner1 = Wallet()
miner2 = Wallet()

print(f"Created wallets:")
print(f"  Sender: {sender.get_public_key()[:20]}...")
print(f"  Receiver: {receiver.get_public_key()[:20]}...")
print(f"  Miner1: {miner1.get_public_key()[:20]}...")
print(f"  Miner2: {miner2.get_public_key()[:20]}...")

node1 = "http://localhost:5000"
node2 = "http://localhost:5001"

def create_signed_transaction(sender_wallet, receiver_pub, amount, fee=1):
    tx_data = {
        "sender": sender_wallet.get_public_key(),
        "receiver": receiver_pub,
        "amount": amount,
        "fee": fee
    }
    message = f"{tx_data['sender']}{tx_data['receiver']}{tx_data['amount']}{tx_data['fee']}"
    signature = sender_wallet.sign_message(message)
    tx_data["signature"] = signature
    return tx_data

def get_network_status():
    health1 = requests.get(f"{node1}/health").json()
    health2 = requests.get(f"{node2}/health").json()
    return health1, health2

def sync_network():
    """Ensure network is synchronized"""
    requests.get(f"{node1}/nodes/resolve")
    requests.get(f"{node2}/nodes/resolve")
    time.sleep(1)

# Step 1: Network Setup
print("\n1. 📡 Network Setup")
health1, health2 = get_network_status()
print(f"Node1: {health1['chain_length']} blocks, {health1['nodes_count']} peers")
print(f"Node2: {health2['chain_length']} blocks, {health2['nodes_count']} peers")

# Step 2: Transaction Test
print("\n2. 💰 Transaction Test")
print("Funding sender account...")
requests.post(f"{node1}/mine", json={"miner_address": sender.get_public_key()})
sync_network()

print("Creating transaction...")
tx = create_signed_transaction(sender, receiver.get_public_key(), 5, 1)
result = requests.post(f"{node1}/transaction", json=tx)
print(f"Transaction: {result.json()}")

# Check mempools
mempool1 = requests.get(f"{node1}/mempool").json()
mempool2 = requests.get(f"{node2}/mempool").json()
print(f"Mempools - Node1: {mempool1['count']}, Node2: {mempool2['count']}")

# Step 3: Mining Test
print("\n3. ⛏️ Mining Test")
print("Mining on Node1...")
result1 = requests.post(f"{node1}/mine", json={"miner_address": miner1.get_public_key()})
print(f"Node1: {result1.json()}")

print("Mining on Node2...")
result2 = requests.post(f"{node2}/mine", json={"miner_address": miner2.get_public_key()})
print(f"Node2: {result2.json()}")

# Step 4: Synchronization Test
print("\n4. 🔄 Synchronization Test")
sync_network()
health1, health2 = get_network_status()
print(f"After sync - Node1: {health1['chain_length']} blocks, Node2: {health2['chain_length']} blocks")

# Step 5: Balance Verification
print("\n5. 📊 Balance Verification")
def check_balances():
    balances = {}
    for node in [node1, node2]:
        balances[node] = {
            'sender': requests.get(f"{node}/balance/{sender.get_public_key()}").json()['balance'],
            'receiver': requests.get(f"{node}/balance/{receiver.get_public_key()}").json()['balance'],
            'miner1': requests.get(f"{node}/balance/{miner1.get_public_key()}").json()['balance'],
            'miner2': requests.get(f"{node}/balance/{miner2.get_public_key()}").json()['balance']
        }
    return balances

balances = check_balances()
print("Balances across nodes:")
for node, balance in balances.items():
    print(f"  {node}:")
    for account, amount in balance.items():
        print(f"    {account}: {amount}")

# Step 6: Final Network Health
print("\n6. ❤️ Final Network Health")
health1, health2 = get_network_status()
print(f"Node1: {health1}")
print(f"Node2: {health2}")

# Verification
chains_synced = health1['chain_length'] == health2['chain_length']
nodes_connected = health1['nodes_count'] > 0 and health2['nodes_count'] > 0

if chains_synced and nodes_connected:
    print("🎉 ALL SYSTEMS GO! Your blockchain network is fully operational!")
else:
    print("⚠️ Some issues detected")

print("\n🏁 COMPREHENSIVE TEST COMPLETE!")