const http = require('http');

async function main() {
    const res = await fetch('http://127.0.0.1:9223/json');
    const tabs = await res.json();
    const tab = tabs.find(t => t.url.includes('performance'));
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
        const res = await send('Runtime.evaluate', {
            expression: `({
                url: window.location.href,
                readyState: document.readyState,
                kpiWinrate: document.getElementById('kpiWinrate')?.innerText,
                kpiTrades: document.getElementById('kpiTrades')?.innerText,
                kpiCum: document.getElementById('kpiCum')?.innerText,
                hasLastPerfData: typeof lastPerfData !== 'undefined' && !!lastPerfData,
                lastPerfDataValue: typeof lastPerfData !== 'undefined' ? lastPerfData : 'NOT_FOUND',
                chartInstancesKeys: typeof chartInstances !== 'undefined' ? Object.keys(chartInstances) : null
            })`,
            returnByValue: true
        });
        console.log('CURRENT TAB STATE:', JSON.stringify(res.result.value, null, 2));
        process.exit(0);
    };
}

main().catch(console.error);

