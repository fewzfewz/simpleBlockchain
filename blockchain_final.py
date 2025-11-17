# blockchain_final.py
from flask import Flask, request, jsonify
import hashlib
import time
from ecdsa import SigningKey, VerifyingKey, SECP256k1
import requests
from urllib.parse import urlparse

app = Flask(__name__)

# ===== WALLET CLASS =====
class Wallet:
    def __init__(self):
        self.private_key = SigningKey.generate(curve=SECP256k1)
        self.public_key = self.private_key.get_verifying_key()

    def get_private_key(self):
        return self.private_key.to_string().hex()

    def get_public_key(self):
        return self.public_key.to_string().hex()

    def get_address(self):
        sha = hashlib.sha256(self.public_key.to_string()).digest()
        return hashlib.new('ripemd160', sha).hexdigest()

    def sign_message(self, message: str):
        return self.private_key.sign(message.encode()).hex()

# ===== TRANSACTION CLASS =====
class Transaction:
    def __init__(self, sender, receiver, amount, fee=0, signature=None):
        self.sender = sender
        self.receiver = receiver
        self.amount = amount
        self.fee = fee
        self.signature = signature

    def get_message(self):
        return f"{self.sender}{self.receiver}{self.amount}{self.fee}"

    def is_valid(self):
        if self.sender == "SYSTEM":
            return True
        if not self.signature:
            return False
        try:
            message = self.get_message()
            vk = VerifyingKey.from_string(bytes.fromhex(self.sender), curve=SECP256k1)
            return vk.verify(bytes.fromhex(self.signature), message.encode())
        except:
            return False

    def to_dict(self):
        return {
            'sender': self.sender,
            'receiver': self.receiver,
            'amount': self.amount,
            'fee': self.fee,
            'signature': self.signature
        }

# ===== BLOCK CLASS =====
class Block:
    def __init__(self, index, transactions, previous_hash, difficulty=2):
        self.index = index
        self.timestamp = time.time()
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = 0
        self.difficulty = difficulty
        self.hash = self.mine_block()

    def calculate_hash(self):
        tx_str = "".join([tx.get_message() for tx in self.transactions])
        block_str = f"{self.index}{self.timestamp}{tx_str}{self.previous_hash}{self.nonce}"
        return hashlib.sha256(block_str.encode()).hexdigest()

    def mine_block(self):
        prefix = "0" * self.difficulty
        while True:
            h = self.calculate_hash()
            if h.startswith(prefix):
                return h
            self.nonce += 1

    def to_dict(self):
        return {
            'index': self.index,
            'timestamp': self.timestamp,
            'transactions': [tx.to_dict() for tx in self.transactions],
            'previous_hash': self.previous_hash,
            'hash': self.hash,
            'nonce': self.nonce
        }
#===== BLOCKCHAIN CLASS =====


class Blockchain:
    def __init__(self, difficulty=2, reward=10):
        self.difficulty = difficulty
        self.reward = reward
        self.chain = [Block(0, [], "0", difficulty)]
        self.mempool = []
        self.nodes = set()
        print("🆕 New blockchain created!")

    def get_last_block(self):
        return self.chain[-1]

    def add_transaction(self, transaction):
        if transaction.is_valid():
            self.mempool.append(transaction)
            return True
        return False

    def mine_pending_transactions(self, miner_address):
        total_fees = sum(tx.fee for tx in self.mempool) if self.mempool else 0
        reward_tx = Transaction("SYSTEM", miner_address, self.reward + total_fees)
        
        if self.mempool:
            block_transactions = self.mempool.copy()
            block_transactions.append(reward_tx)
            self.mempool = []
        else:
            block_transactions = [reward_tx]
        
        block = Block(len(self.chain), block_transactions, self.get_last_block().hash, self.difficulty)
        self.chain.append(block)
        return block

    def get_balance(self, public_key):
        balance = 0
        for block in self.chain:
            for tx in block.transactions:
                if tx.sender == public_key:
                    balance -= (tx.amount + tx.fee)
                if tx.receiver == public_key:
                    balance += tx.amount
        return balance

    # ===== CONSENSUS METHODS =====
    def register_node(self, address):
        """Register a new node"""
        try:
            if address.startswith('http://'):
                parsed = urlparse(address)
                node_address = parsed.netloc or parsed.path
            else:
                node_address = address
                
            self.nodes.add(node_address)
            print(f"✅ Registered node: {node_address}")
            return True
        except Exception as e:
            print(f"❌ Failed to register node {address}: {e}")
            return False

    def is_chain_valid(self, chain_data):
        """Simple chain validation - check basic structure and PoW"""
        try:
            # Check genesis block
            if chain_data[0]['index'] != 0:
                print("❌ Invalid genesis block")
                return False

            # Check each subsequent block
            for i in range(1, len(chain_data)):
                current = chain_data[i]
                previous = chain_data[i-1]

                # Check block index order
                if current['index'] != previous['index'] + 1:
                    print(f"❌ Invalid block index at {current['index']}")
                    return False

                # Check chain linkage
                if current['previous_hash'] != previous['hash']:
                    print(f"❌ Invalid chain linkage at block {current['index']}")
                    return False

                # Check Proof of Work (simple check)
                if not current['hash'].startswith("0" * self.difficulty):
                    print(f"❌ Invalid Proof of Work at block {current['index']}")
                    return False

            print("✅ Chain validation passed")
            return True
            
        except Exception as e:
            print(f"❌ Chain validation error: {e}")
            return False

    def parse_chain(self, chain_data):
        """Convert chain data (list of dicts) to Block objects"""
        chain = []
        for block_dict in chain_data:
            # Convert transactions
            transactions = []
            for tx_dict in block_dict['transactions']:
                tx = Transaction(
                    tx_dict['sender'],
                    tx_dict['receiver'],
                    tx_dict['amount'],
                    tx_dict.get('fee', 0),
                    tx_dict.get('signature')
                )
                transactions.append(tx)
            
            # Create block with pre-mined values
            block = Block(
                block_dict['index'],
                transactions,
                block_dict['previous_hash'],
                self.difficulty
            )
            # Override with the actual mined values
            block.timestamp = block_dict['timestamp']
            block.nonce = block_dict['nonce'] 
            block.hash = block_dict['hash']
            chain.append(block)
        
        return chain

    def resolve_conflicts(self):
        """Working consensus that actually synchronizes chains"""
        print(f"🔍 Resolving conflicts with {len(self.nodes)} neighbours...")
        
        if not self.nodes:
            print("❌ No nodes registered for consensus")
            return False

        neighbours = self.nodes
        new_chain_data = None
        max_length = len(self.chain)

        for node in neighbours:
            try:
                print(f"📡 Checking node: {node}")
                response = requests.get(f'http://{node}/chain', timeout=5)
                if response.status_code == 200:
                    their_chain_data = response.json()
                    their_length = len(their_chain_data)
                    
                    print(f"   Node {node} has {their_length} blocks (we have {max_length})")

                    # If their chain is longer, validate and replace
                    if their_length > max_length:
                        print(f"   ⚠️ Found longer chain, validating...")
                        
                        if self.is_chain_valid(their_chain_data):
                            max_length = their_length
                            new_chain_data = their_chain_data
                            print(f"   ✅ Valid longer chain found!")
                        else:
                            print(f"   ❌ Chain validation failed")
                            
            except Exception as e:
                print(f"   ❌ Error checking node {node}: {e}")
                continue

        # Replace our chain if we found a longer valid one
        if new_chain_data:
            print(f"🔄 Replacing our chain ({len(self.chain)} blocks) with new chain ({len(new_chain_data)} blocks)")
            
            # Convert and replace the chain
            self.chain = self.parse_chain(new_chain_data)
            
            print(f"✅ Chain replaced successfully! New length: {len(self.chain)}")
            return True

        print("✅ Our chain remains authoritative")
        return False
    
    # Add this debug method to your Blockchain class
    def debug_chain_comparison(self, their_chain_data):
        """Debug why chains might not be synchronizing"""
        print(f"🔍 DEBUG: Our chain length: {len(self.chain)}")
        print(f"🔍 DEBUG: Their chain length: {len(their_chain_data)}")
        
        if len(their_chain_data) > len(self.chain):
            print("✅ Their chain is longer - should sync")
            
            # Check genesis block
            if their_chain_data[0]['index'] == 0:
                print("✅ Genesis block valid")
            else:
                print("❌ Genesis block invalid")
                
            # Check chain structure
            valid_structure = True
            for i in range(1, len(their_chain_data)):
                if their_chain_data[i]['index'] != i:
                    print(f"❌ Invalid block index at position {i}")
                    valid_structure = False
                    break
                    
            if valid_structure:
                print("✅ Chain structure valid")
            else:
                print("❌ Chain structure invalid")
                
        else:
            print("❌ Their chain is not longer - no sync needed")
    # Add this improved resolve_conflicts method to your Blockchain class
    
# ===== FLASK APP =====
blockchain = Blockchain()

@app.route('/chain', methods=['GET'])
def get_chain():
    chain_data = [block.to_dict() for block in blockchain.chain]
    return jsonify(chain_data)

@app.route('/transaction', methods=['POST'])
def add_transaction():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400
            
        tx = Transaction(
            sender=data['sender'],
            receiver=data['receiver'],
            amount=data['amount'],
            fee=data.get('fee', 0),
            signature=data['signature']
        )
        
        if blockchain.add_transaction(tx):
            return jsonify({"message": "Transaction added to mempool"})
        else:
            return jsonify({"error": "Invalid transaction"}), 400
            
    except Exception as e:
        return jsonify({"error": f"Transaction failed: {str(e)}"}), 400

@app.route('/mine', methods=['POST'])
def mine_block():
    try:
        data = request.get_json()
        miner_address = data.get('miner_address') or data.get('miner')
        if not miner_address:
            return jsonify({"error": "Miner address required"}), 400
        
        block = blockchain.mine_pending_transactions(miner_address)
        return jsonify({
            "message": f"Block {block.index} mined",
            "block_hash": block.hash,
            "transactions": len(block.transactions)
        })
    except Exception as e:
        return jsonify({"error": f"Mining failed: {str(e)}"}), 500

@app.route('/balance/<public_key>', methods=['GET'])
def get_balance(public_key):
    try:
        balance = blockchain.get_balance(public_key)
        return jsonify({"balance": balance})
    except Exception as e:
        return jsonify({"error": f"Balance check failed: {str(e)}"}), 400

@app.route('/mempool', methods=['GET'])
def get_mempool():
    mempool_data = [tx.to_dict() for tx in blockchain.mempool]
    return jsonify({
        "pending_transactions": mempool_data,
        "count": len(blockchain.mempool)
    })

# ===== CONSENSUS ENDPOINTS =====
@app.route('/nodes/register', methods=['POST'])
def register_nodes():
    try:
        data = request.get_json()
        if not data or 'nodes' not in data:
            return jsonify({"error": "Please supply a list of nodes"}), 400
        
        registered = []
        for node in data['nodes']:
            if blockchain.register_node(node):
                registered.append(node)
        
        return jsonify({
            "message": "Nodes registered successfully",
            "registered_nodes": registered,
            "total_nodes": list(blockchain.nodes)
        })
    except Exception as e:
        return jsonify({"error": f"Registration failed: {str(e)}"}), 500

@app.route('/nodes/resolve', methods=['GET'])
def resolve_conflicts():
    try:
        replaced = blockchain.resolve_conflicts()
        if replaced:
            return jsonify({"message": "Chain was replaced"})
        else:
            return jsonify({"message": "Our chain is authoritative"})
    except Exception as e:
        return jsonify({"error": f"Consensus failed: {str(e)}"}), 500

@app.route('/nodes', methods=['GET'])
def get_nodes():
    return jsonify({"nodes": list(blockchain.nodes)})

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "healthy",
        "chain_length": len(blockchain.chain),
        "mempool_size": len(blockchain.mempool),
        "nodes_count": len(blockchain.nodes)
    })

if __name__ == '__main__':
    import sys
    port = 5000 if len(sys.argv) < 2 else int(sys.argv[1])
    print(f"🚀 Starting FINAL blockchain on port {port}")
    print("✅ All endpoints available:")
    print("   /chain, /transaction, /mine, /balance/<key>")
    print("   /mempool, /nodes/register, /nodes/resolve, /nodes, /health")
    app.run(debug=True, port=port, use_reloader=False)