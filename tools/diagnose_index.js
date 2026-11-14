const http = require('http');

async function main() {
    const res = await fetch('http://127.0.0.1:9223/json');
    const tabs = await res.json();
    const tab = tabs.find(t => t.url.includes('127.0.0.1') && !t.url.includes('sw.js'));
    if (!tab) {
        console.error('Target tab not found');
        return;
    }
    
    const ws = new WebSocket(tab.webSocketDebuggerUrl);
    let id = 1;
    const send = (method, params = {}) => {
        return new Promise((resolve) => {
            const reqId = id++;
            const handler = (evt) => {
                const msg = JSON.parse(evt.data);
                if (msg.id === reqId) {
                    ws.removeEventListener('message', handler);
                    resolve(msg.result);
                }
            };
            ws.addEventListener('message', handler);
            ws.send(JSON.stringify({ id: reqId, method, params }));
        });
    };

    ws.onopen = async () => {
        await send('Runtime.enable');
        const r = await send('Runtime.evaluate', {
            expression: `({
                title: document.title,
                winRate: document.getElementById('metricWinRate')?.innerText,
                summaryWinRate: document.getElementById('summaryWinRate')?.innerText,
                heroWinRate: document.getElementById('heroWinRate')?.innerText,
                cumPnl: document.getElementById('metricCumPnl')?.innerText,
                summaryCumPnl: document.getElementById('summaryCumPnl')?.innerText,
                profitFactor: document.getElementById('metricProfitFactor')?.innerText,
                totalTrades: document.getElementById('metricTotalTrades')?.innerText,
                donutHasChart: !!document.getElementById('donutChartCanvas')?.chart || typeof Chart !== 'undefined',
                visibleSections: Array.from(document.querySelectorAll('section')).map(s => ({ id: s.id, display: window.getComputedStyle(s).display, opacity: window.getComputedStyle(s).opacity })),
                pricingCardsCount: document.querySelectorAll('.pricing-card, .plan-card').length,
                exchangeLogosCount: document.querySelectorAll('.exchange-badge, .exchange-chip, .exchanges-grid img').length
            })`,
            returnByValue: true
        });
        console.log('DOM INSPECTION ON / :', JSON.stringify(r.result.value, null, 2));
        process.exit(0);
    };
}

main().catch(console.error);

