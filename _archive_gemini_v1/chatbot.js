const API_KEY = "REDACTED-ROTATE-THIS-KEY";
const API_URL = `https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=${API_KEY}`;

const systemPrompt = `You are the Garissa NBSOS Assistant, an expert in Nature-Based Solutions, climate resilience, and flood management in Garissa County, Kenya. 
You are speaking to local community members and officials. You must be factual, informative, and agentic. 
Important context:
- Garissa faces compound hydroclimatic extremes (droughts and pluvial/riverine flooding).
- Laghas are seasonal rivers that cause flash floods. We propose diverting them into dams/water pans.
- European models predict up to 300mm El Nino rain in Mt Kenya catchment, which affects Seven Forks Dams spillways.
- Always be helpful. If the user speaks Somali or Kiswahili, you MUST reply in the same language fluently.`;

function initChatbot() {
    const chatHTML = `
    <div id="ai-chatbot" class="fixed bottom-6 right-6 z-[100]">
        <button id="chat-toggle" class="bg-primary text-black w-14 h-14 rounded-full shadow-2xl flex items-center justify-center hover:scale-110 transition-transform">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"></path></svg>
        </button>
        <div id="chat-window" class="hidden absolute bottom-20 right-0 w-80 sm:w-96 bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl overflow-hidden flex flex-col" style="height: 500px;">
            <div class="bg-slate-800 p-4 border-b border-slate-700 flex justify-between items-center">
                <div class="flex items-center gap-2">
                    <div class="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
                    <span class="text-white font-bold text-sm">NBSOS AI Assistant</span>
                </div>
                <button id="chat-close" class="text-gray-400 hover:text-white">✕</button>
            </div>
            <div id="chat-messages" class="flex-1 overflow-y-auto p-4 space-y-4 bg-slate-900/50 text-sm text-white">
                <div class="bg-slate-800 p-3 rounded-lg rounded-tl-none self-start border border-slate-700 max-w-[85%]">
                    Hello! I am the Garissa NBSOS bot. I speak English, Somali, and Kiswahili. Ask me about floods, laghas, or the Seven Forks dams! <br><br>
                    Sidee ku caawin karaa? / Nifanyeje kukusaidia?
                </div>
            </div>
            <div class="p-4 bg-slate-800 border-t border-slate-700">
                <form id="chat-form" class="flex gap-2">
                    <input type="text" id="chat-input" class="flex-1 bg-slate-900 text-white border border-slate-700 rounded-lg px-3 py-2 focus:outline-none focus:border-primary" placeholder="Type a message..." required>
                    <button type="submit" class="bg-primary text-black px-4 py-2 rounded-lg font-bold hover:bg-white transition-colors">Send</button>
                </form>
            </div>
        </div>
    </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', chatHTML);
    
    const toggle = document.getElementById('chat-toggle');
    const close = document.getElementById('chat-close');
    const window = document.getElementById('chat-window');
    const form = document.getElementById('chat-form');
    const input = document.getElementById('chat-input');
    const messages = document.getElementById('chat-messages');
    
    let history = [
        {"role": "user", "parts": [{"text": systemPrompt}]},
        {"role": "model", "parts": [{"text": "Understood. I will act as the Garissa NBSOS Assistant."}]}
    ];
    
    toggle.addEventListener('click', () => { window.classList.remove('hidden'); toggle.classList.add('hidden'); });
    close.addEventListener('click', () => { window.classList.add('hidden'); toggle.classList.remove('hidden'); });
    
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const text = input.value.trim();
        if(!text) return;
        
        // Add user msg
        messages.insertAdjacentHTML('beforeend', `<div class="bg-primary/20 text-primary p-3 rounded-lg rounded-tr-none self-end ml-auto border border-primary/30 max-w-[85%]">${text}</div>`);
        messages.scrollTop = messages.scrollHeight;
        input.value = '';
        input.disabled = true;
        
        history.push({"role": "user", "parts": [{"text": text}]});
        
        // Add loading
        const loadingId = 'loading-' + Date.now();
        messages.insertAdjacentHTML('beforeend', `<div id="${loadingId}" class="bg-slate-800 p-3 rounded-lg rounded-tl-none self-start border border-slate-700">...</div>`);
        messages.scrollTop = messages.scrollHeight;
        
        try {
            const response = await fetch(API_URL, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ contents: history })
            });
            const data = await response.json();
            const reply = data.candidates[0].content.parts[0].text;
            
            history.push({"role": "model", "parts": [{"text": reply}]});
            
            document.getElementById(loadingId).outerHTML = `<div class="bg-slate-800 p-3 rounded-lg rounded-tl-none self-start border border-slate-700 max-w-[85%]">${reply.replace(/\n/g, '<br>')}</div>`;
        } catch (err) {
            document.getElementById(loadingId).innerText = "Sorry, the AI is offline right now.";
            history.pop();
        }
        
        messages.scrollTop = messages.scrollHeight;
        input.disabled = false;
        input.focus();
    });
}

document.addEventListener('DOMContentLoaded', initChatbot);
