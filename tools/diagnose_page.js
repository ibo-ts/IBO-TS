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
        ws.addEventListener('message', (evt) => {
            const msg = JSON.parse(evt.data);
            if (msg.method === 'Runtime.consoleAPICalled') {
                console.log('[CONSOLE]', msg.params.type, msg.params.args.map(a => a.value !== undefined ? a.value : JSON.stringify(a)).join(' '));
            } else if (msg.method === 'Runtime.exceptionThrown') {
                console.error('[UNCAUGHT EXCEPTION]', JSON.stringify(msg.params.exceptionDetails, null, 2));
            } else if (msg.method === 'Network.requestWillBeSent') {
                console.log('[REQ]', msg.params.request.method, msg.params.request.url);
            } else if (msg.method === 'Network.responseReceived') {
                console.log('[RESP]', msg.params.response.status, msg.params.response.url);
            }
        });

        await send('Runtime.enable');
        await send('Log.enable');
        await send('Network.enable');
        await send('Page.enable');

        console.log('--- RELOADING PAGE NOW ---');
        await send('Page.reload');

        // Wait 5 seconds
        await new Promise(r => setTimeout(r, 5000));

        const stateRes = await send('Runtime.evaluate', {
            expression: `({
                winRate: document.getElementById('metricWinRate')?.innerText,
                summaryWinRate: document.getElementById('summaryWinRate')?.innerText,
                summaryCumPnl: document.getElementById('summaryCumPnl')?.innerText,
                summaryTotalTrades: document.getElementById('summaryTotalTrades')?.innerText,
                donutCanvas: !!document.getElementById('donutChartCanvas'),
                hasChart: typeof Chart !== 'undefined',
                pnlDataPresent: !!(typeof state !== 'undefined' && state.pnlData),
                currentTimeframe: typeof state !== 'undefined' ? state.currentTimeframe : null,
                performanceRequestSeq: typeof performanceRequestSeq !== 'undefined' ? performanceRequestSeq : null
            })`,
            returnByValue: true
        });
        console.log('--- FINAL STATE AFTER 5s ---', JSON.stringify(stateRes.result.value, null, 2));
        process.exit(0);
    };
}

main().catch(console.error);
