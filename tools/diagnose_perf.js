const http = require('http');

async function main() {
    const res = await fetch('http://127.0.0.1:9223/json');
    const tabs = await res.json();
    const tab = tabs.find(t => t.url.includes('performance'));
    if (!tab) {
        console.error('Target tab not found, available tabs:', tabs.map(t => t.url));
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
                console.log('[PERF CONSOLE]', msg.params.type, msg.params.args.map(a => a.value !== undefined ? a.value : JSON.stringify(a)).join(' '));
            } else if (msg.method === 'Runtime.exceptionThrown') {
                console.error('[PERF EXCEPTION]', JSON.stringify(msg.params.exceptionDetails, null, 2));
            } else if (msg.method === 'Network.responseReceived') {
                const r = msg.params.response;
                if (r.status >= 400) console.error('[PERF HTTP ERR]', r.status, r.url);
            }
        });

        await send('Runtime.enable');
        await send('Log.enable');
        await send('Network.enable');
        await send('Page.enable');

        console.log('--- NAVIGATING FRESH TO /performance ---');
        await send('Page.navigate', { url: 'http://127.0.0.1/performance' });

        // Wait 4 seconds for all requests to settle
        await new Promise(r => setTimeout(r, 4000));

        const stateRes = await send('Runtime.evaluate', {
            expression: `({
                kpiWinrate: document.getElementById('kpiWinrate')?.innerText,
                kpiTrades: document.getElementById('kpiTrades')?.innerText,
                kpiCum: document.getElementById('kpiCum')?.innerText,
                lastPerfDataExists: typeof lastPerfData !== 'undefined' && !!lastPerfData,
                chartCount: typeof chartInstances !== 'undefined' ? Object.keys(chartInstances).length : 0,
                hasChartObj: typeof Chart !== 'undefined'
            })`,
            returnByValue: true
        });
        console.log('--- FRESH NAVIGATION RESULT ---', JSON.stringify(stateRes.result.value, null, 2));
        process.exit(0);
    };
}

main().catch(console.error);
