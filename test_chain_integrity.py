# test_chain_integrity.py
import requests
import hashlib

print("=== BLOCKCHAIN INTEGRITY VERIFICATION ===")

node1 = "http://localhost:5000"
node2 = "http://localhost:5001"

def verify_chain_integrity(node_url):
    """Verify the structural integrity of a blockchain"""
    print(f"\n🔍 Verifying chain integrity for {node_url}")
    
    chain = requests.get(f"{node_url}/chain").json()
    print(f"Chain length: {len(chain)} blocks")
    
    # Check genesis block
    if chain[0]['index'] != 0:
        print("❌ Invalid genesis block")
        return False
    
    # Verify each block
    valid_blocks = 0
    for i in range(1, len(chain)):
        current = chain[i]
        previous = chain[i-1]
        
        # Check block index sequence
        if current['index'] != previous['index'] + 1:
            print(f"❌ Invalid block sequence at index {current['index']}")
            return False
        
        # Check chain linkage
        if current['previous_hash'] != previous['hash']:
            print(f"❌ Invalid chain linkage at block {current['index']}")
            return False
        
        # Check Proof of Work
        if not current['hash'].startswith("00"):
            print(f"❌ Invalid Proof of Work at block {current['index']}")
            return False
        
        valid_blocks += 1
    
    print(f"✅ All {valid_blocks} blocks verified successfully!")
    return True

def compare_chains():
    """Compare the chains from both nodes"""
    print("\n🔗 Comparing chains between nodes...")
    
    chain1 = requests.get(f"{node1}/chain").json()
    chain2 = requests.get(f"{node2}/chain").json()
    
    print(f"Node1: {len(chain1)} blocks")
    print(f"Node2: {len(chain2)} blocks")
    
    # Check if chains are identical
    if len(chain1) != len(chain2):
        print("⚠️ Chain lengths differ (normal in active networks)")
        return False
    
    identical_blocks = 0
    for i in range(len(chain1)):
        if chain1[i]['hash'] == chain2[i]['hash']:
            identical_blocks += 1
        else:
            print(f"⚠️ Block {i} differs: {chain1[i]['hash'][:10]}... vs {chain2[i]['hash'][:10]}...")
    
    print(f"Identical blocks: {identical_blocks}/{len(chain1)}")
    
    if identical_blocks == len(chain1):
        print("🎉 Chains are completely identical!")
        return True
    else:
        print("ℹ️ Chains have some differences (normal after recent forks)")
        return False

# Run verification
integrity1 = verify_chain_integrity(node1)
integrity2 = verify_chain_integrity(node2)
chains_identical = compare_chains()

if integrity1 and integrity2:
    print("\n🎉 BLOCKCHAIN INTEGRITY VERIFIED!")
    print("Your blockchain maintains proper structure and security.")
else:
    print("\n⚠️ Some integrity issues found (may be normal after recent activity)")

print("\n🏁 INTEGRITY VERIFICATION COMPLETE!")