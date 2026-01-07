import { useState } from 'react';

interface Message {
    id: number;
    text: string;
    sender: 'user' | 'bot';
}

function App() {
    const [messages, setMessages] = useState<Message[]>([
        { id: 1, text: "Hello! I am GymBot. How can I help?", sender: 'bot' }
    ]);
    const [input, setInput] = useState("");
    const [isLoading, setIsLoading] = useState(false);

    const [tenantId, setTenantId] = useState(1);

    const sendMessage = async (text: string) => {
        if (!text.trim()) return;

        const userMsg: Message = { id: Date.now(), text, sender: 'user' };
        setMessages(prev => [...prev, userMsg]);
        setIsLoading(true);

        try {
            const response = await fetch('http://localhost:8000/message', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: text,
                    tenant_id: tenantId,
                    user_id: `web_user_${tenantId}_${Date.now()}` // Unique user per tenant session test
                }),
            });

            const data = await response.json();
            const botMsg: Message = { id: Date.now() + 1, text: data.reply, sender: 'bot' };
            setMessages(prev => [...prev, botMsg]);
        } catch (error) {
            console.error("Error sending message:", error);
            const errorMsg: Message = { id: Date.now() + 1, text: "Error connecting to server.", sender: 'bot' };
            setMessages(prev => [...prev, errorMsg]);
        } finally {
            setIsLoading(false);
        }
    };

    const handleSend = () => {
        sendMessage(input);
        setInput("");
    };

    return (
        <div style={{ maxWidth: '600px', margin: '0 auto', padding: '20px', fontFamily: 'sans-serif' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <h1 style={{ margin: 0 }}>Gym Chatbot</h1>
                <select
                    value={tenantId}
                    onChange={(e) => {
                        setTenantId(Number(e.target.value));
                        setMessages([{ id: Date.now(), text: "System: Switched Tenant. Start chatting!", sender: 'bot' }]);
                    }}
                    style={{ padding: '8px', borderRadius: '4px' }}
                >
                    <option value={1}>Gym A (Default)</option>
                    <option value={2}>Gym B (New)</option>
                </select>
            </div>

            <div style={{
                border: '1px solid #ccc',
                borderRadius: '8px',
                height: '400px',
                overflowY: 'auto',
                padding: '10px',
                marginBottom: '20px',
                display: 'flex',
                flexDirection: 'column',
                gap: '10px',
                backgroundColor: '#fff',
                color: '#000'
            }}>
                {messages.map(msg => (
                    <div key={msg.id} style={{
                        alignSelf: msg.sender === 'user' ? 'flex-end' : 'flex-start',
                        backgroundColor: msg.sender === 'user' ? '#007bff' : '#f1f1f1',
                        color: msg.sender === 'user' ? '#fff' : '#000',
                        padding: '8px 12px',
                        borderRadius: '12px',
                        maxWidth: '70%',
                        whiteSpace: 'pre-wrap',
                        textAlign: 'left'
                    }}>
                        {msg.text}
                    </div>
                ))}
                {isLoading && <div style={{ alignSelf: 'flex-start', fontStyle: 'italic', color: '#666' }}>Typing...</div>}
            </div>

            <div style={{ display: 'flex', gap: '10px', marginBottom: '10px' }}>
                <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                    placeholder="Type a message..."
                    style={{ flex: 1, padding: '10px', borderRadius: '4px', border: '1px solid #ccc' }}
                />
                <button onClick={handleSend} disabled={isLoading} style={{ padding: '10px 20px', cursor: 'pointer' }}>Send</button>
            </div>

            <div style={{ display: 'flex', gap: '10px' }}>
                <button onClick={() => sendMessage("What are the fees?")} style={{ padding: '8px 16px', background: '#eee', border: 'none', borderRadius: '4px', cursor: 'pointer', color: '#333' }}>
                    Show Fees
                </button>
                <button onClick={() => sendMessage("I want to book a class")} style={{ padding: '8px 16px', background: '#eee', border: 'none', borderRadius: '4px', cursor: 'pointer', color: '#333' }}>
                    Book Session
                </button>
                <button onClick={() => sendMessage("Show schedule")} style={{ padding: '8px 16px', background: '#eee', border: 'none', borderRadius: '4px', cursor: 'pointer', color: '#333' }}>
                    Schedule
                </button>
            </div>
        </div>
    );
}

export default App;
