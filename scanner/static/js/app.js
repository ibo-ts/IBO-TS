/**
 * Bitunix Futures Scanner - Web UI Controller & Live Chart Engine
 * ===============================================================
 * Dynamic Equity Curve with Bullish (+1% TP) vs Bearish (-1% SL) trajectory,
 * live multi-timeframe precision tracking, and real-time PnL table.
 */

let equityChart = null;
let winLossChart = null;
let timeframeChart = null;
let allClosedTrades = [];

document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    fetchLiveData();
    setInterval(fetchLiveData, 1500); // 1.5s refresh cycle
});

/* ==========================================================================
   CHART INITIALIZATION
   ========================================================================== */

function initCharts() {
    // 1. Interactive Equity Growth Line Chart
    const ctxEquity = document.getElementById('equityCurveChart').getContext('2d');
    
    // Create gradient fill
    const greenGradient = ctxEquity.createLinearGradient(0, 0, 0, 300);
    greenGradient.addColorStop(0, 'rgba(16, 185, 129, 0.4)');
    greenGradient.addColorStop(1, 'rgba(16, 185, 129, 0.0)');

    equityChart = new Chart(ctxEquity, {
        type: 'line',
        data: {
            labels: ['Start'],
            datasets: [{
                label: 'Cumulative PnL %',
                data: [0.0],
                borderColor: '#10b981',
                borderWidth: 2.5,
                backgroundColor: greenGradient,
                fill: true,
                tension: 0.25,
                pointRadius: 4,
                pointHoverRadius: 7,
                pointBackgroundColor: function(context) {
                    const idx = context.dataIndex;
                    if (idx === 0) return '#00f2fe';
                    const prev = context.dataset.data[idx - 1] || 0;
                    const curr = context.dataset.data[idx] || 0;
                    return curr >= prev ? '#10b981' : '#ef4444'; // Green for Bullish TP, Red for Bearish SL
                },
                pointBorderColor: '#ffffff',
                pointBorderWidth: 1.5,
                segment: {
                    borderColor: function(ctx) {
                        const prev = ctx.p0.parsed.y;
                        const curr = ctx.p1.parsed.y;
                        // Bullish step up -> Bright Green | Bearish step down -> Bright Crimson Red
                        return curr >= prev ? '#10b981' : '#ef4444';
                    }
                }
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 400 },
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(13, 20, 36, 0.95)',
                    titleColor: '#00f2fe',
                    bodyColor: '#ffffff',
                    borderColor: 'rgba(255, 255, 255, 0.15)',
                    borderWidth: 1,
                    padding: 12,
                    displayColors: false,
                    callbacks: {
                        title: function(items) {
                            return items[0].label;
                        },
                        label: function(item) {
                            const val = item.raw;
                            const sign = val >= 0 ? '+' : '';
                            return `Cumulative PnL: ${sign}${val.toFixed(2)}%`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255, 255, 255, 0.04)' },
                    ticks: { color: '#94a3b8', font: { size: 11, family: 'JetBrains Mono' }, maxRotation: 45 }
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.06)' },
                    ticks: {
                        color: '#94a3b8',
                        font: { size: 11, family: 'JetBrains Mono' },
                        callback: function(value) {
                            return (value >= 0 ? '+' : '') + value.toFixed(1) + '%';
                        }
                    }
                }
            }
        }
    });

    // 2. Win / Loss Doughnut Chart
    const ctxDoughnut = document.getElementById('winLossDoughnut').getContext('2d');
    winLossChart = new Chart(ctxDoughnut, {
        type: 'doughnut',
        data: {
            labels: ['Wins (TP +1%)', 'Losses (SL -1%)'],
            datasets: [{
                data: [0, 0],
                backgroundColor: ['#10b981', '#ef4444'],
                borderColor: '#0a0e17',
                borderWidth: 3,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '75%',
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(13, 20, 36, 0.95)',
                    padding: 10
                }
            }
        }
    });

    // 3. Timeframe Win Rate Comparison Bar Chart
    const ctxTfBar = document.getElementById('timeframeBarChart').getContext('2d');
    timeframeChart = new Chart(ctxTfBar, {
        type: 'bar',
        data: {
            labels: ['1m', '3m', '5m', '15m', '30m', '1h', '2h', '4h', '6h', '8h', '12h', '1d'],
            datasets: [{
                label: 'Win Rate %',
                data: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                backgroundColor: function(context) {
                    const val = context.raw || 0;
                    if (val >= 80) return '#10b981';
                    if (val >= 60) return '#00f2fe';
                    if (val >= 50) return '#f59e0b';
                    return '#ef4444';
                },
                borderRadius: 6,
                borderSkipped: false
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8', font: { family: 'JetBrains Mono' } }
                },
                y: {
                    max: 100,
                    min: 0,
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: {
                        color: '#94a3b8',
                        font: { family: 'JetBrains Mono' },
                        callback: val => val + '%'
                    }
                }
            }
        }
    });
}

/* ==========================================================================
   LIVE DATA POLLING & UI UPDATE
   ========================================================================== */

async function fetchLiveData() {
    try {
        const [statusRes, chartRes, precisionRes, confluenceRes, tradesRes] = await Promise.all([
            fetch('/api/status').then(r => r.json()),
            fetch('/api/chart_data').then(r => r.json()),
            fetch('/api/timeframe_precision').then(r => r.json()),
            fetch('/api/confluence_matrix').then(r => r.json()),
            fetch('/api/trades').then(r => r.json())
        ]);

        updateHeaderAndKpis(statusRes);
        updateEquityChart(chartRes);
        updateActivePositionsTable(statusRes.active_positions);
        updateTimeframePrecision(precisionRes);
        updateConfluenceMatrix(confluenceRes);
        updateTradeHistory(tradesRes.closed);

    } catch (err) {
        console.warn('Error fetching live data:', err);
    }
}

function updateHeaderAndKpis(data) {
    // Header Telemetry
    document.getElementById('cycleCount').textContent = data.cycle || 0;
    
    const elapsed = data.elapsed_sec || 0;
    const m = Math.floor(elapsed / 60);
    const s = elapsed % 60;
    document.getElementById('elapsedTime').textContent = `${m}m ${s < 10 ? '0' : ''}${s}s`;

    document.getElementById('liveScanSymbol').textContent = data.scanning_symbol || '--';
    document.getElementById('liveScanPrice').textContent = (data.scanning_price || 0).toFixed(4) + ' USDT';
    
    const chg = data.scanning_chg_24h || 0;
    const chgEl = document.getElementById('liveScanChg');
    chgEl.textContent = (chg >= 0 ? '+' : '') + chg.toFixed(2) + '%';
    chgEl.className = 'badge ' + (chg >= 0 ? 'bg-success' : 'bg-danger');

    // Scanner pulse
    const pulseEl = document.getElementById('scannerPulse');
    const statusTextEl = document.getElementById('scannerStatusText');
    if (data.status === 'RUNNING') {
        pulseEl.className = 'pulse-dot active';
        statusTextEl.textContent = 'SCANNING';
    } else {
        pulseEl.className = 'pulse-dot stopped';
        statusTextEl.textContent = 'PAUSED';
    }

    // KPI Cards
    const sb = data.scoreboard || {};
    const netPnl = sb.net_pnl || 0;
    const pnlEl = document.getElementById('kpiNetPnl');
    pnlEl.textContent = (netPnl >= 0 ? '+' : '') + netPnl.toFixed(2) + '%';
    pnlEl.className = 'kpi-value ' + (netPnl >= 0 ? 'text-success' : 'text-danger');

    document.getElementById('kpiWinRate').textContent = (sb.win_rate || 0).toFixed(1) + '%';
    document.getElementById('kpiWinsCount').textContent = `✔ ${sb.wins || 0} Wins`;
    document.getElementById('kpiLossesCount').textContent = `✖ ${sb.losses || 0} Losses`;

    document.getElementById('kpiActiveCount').textContent = `${sb.active_count || 0} Active`;
    document.getElementById('activeBadgeCount').textContent = `${sb.active_count || 0} Active Signals`;

    if (data.hardware) {
        document.getElementById('kpiHardwareThreads').textContent = `${data.hardware.max_workers} Threads`;
        document.getElementById('kpiCpuCores').textContent = `${data.hardware.cpu_cores} Cores`;
    }

    if (data.settings) {
        document.getElementById('kpiTpVal').textContent = `+${data.settings.tp_pct.toFixed(1)}%`;
        document.getElementById('kpiSlVal').textContent = `-${data.settings.sl_pct.toFixed(1)}%`;
    }

    // Doughnut stats
    document.getElementById('doughnutWinRate').textContent = (sb.win_rate || 0).toFixed(0) + '%';
    document.getElementById('sumWinsCount').textContent = sb.wins || 0;
    document.getElementById('sumLossesCount').textContent = sb.losses || 0;

    if (winLossChart) {
        winLossChart.data.datasets[0].data = [sb.wins || 0, sb.losses || 0];
        winLossChart.update();
    }
}

function updateEquityChart(chartData) {
    if (!equityChart || !chartData.labels) return;

    document.getElementById('chartTotalTrades').textContent = chartData.total_trades || 0;

    equityChart.data.labels = chartData.labels;
    equityChart.data.datasets[0].data = chartData.equity;
    equityChart.update();
}

function updateActivePositionsTable(positions) {
    const tbody = document.getElementById('activePositionsTbody');
    if (!positions || positions.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="11" class="text-center py-4 text-muted">
                    <i class="bi bi-hourglass-split me-2"></i> Scanning markets for 100% Sazegar & High-Harmony triggers...
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = positions.map(p => {
        const isBuy = (p.direction === 'BUY');
        const lightClass = isBuy ? 'pulse-light-green' : 'pulse-light-red';
        const dirBadge = isBuy ? '<span class="badge bg-success-subtle text-success border border-success">LONG</span>' : '<span class="badge bg-danger-subtle text-danger border border-danger">SHORT</span>';
        
        const pnl = p.floating_pnl_pct || 0;
        const pnlClass = pnl >= 0 ? 'pnl-positive' : 'pnl-negative';
        const pnlSign = pnl >= 0 ? '+' : '';
        const pnlIcon = pnl >= 0 ? '📈' : '📉';

        const dur = Math.floor((Date.now() / 1000) - (p.entry_time || (Date.now() / 1000)));
        const durStr = `${Math.floor(dur / 60)}m ${dur % 60}s`;

        return `
            <tr>
                <td class="text-center"><span class="${lightClass}"></span></td>
                <td class="fw-bold text-warning">${p.symbol}</td>
                <td class="text-center">${dirBadge}</td>
                <td class="text-center"><span class="badge bg-dark-subtle text-info border border-secondary">${p.timeframe}</span></td>
                <td class="text-center ${pnlClass}">${pnlIcon} ${pnlSign}${pnl.toFixed(2)}%</td>
                <td class="text-end">${p.entry_price.toFixed(4)}</td>
                <td class="text-end fw-bold text-white">${p.current_price.toFixed(4)}</td>
                <td class="text-end text-success">${p.tp_price.toFixed(4)}</td>
                <td class="text-end text-danger">${p.sl_price.toFixed(4)}</td>
                <td class="text-center"><span class="badge bg-purple-subtle text-purple">${p.synergy_grade || 'STANDARD'}</span></td>
                <td class="text-center text-muted small">${durStr}</td>
            </tr>
        `;
    }).join('');
}

function updateTimeframePrecision(metrics) {
    const tbody = document.getElementById('timeframePrecisionTbody');
    if (!metrics || metrics.length === 0) return;

    const tfLabels = [];
    const tfWinRates = [];

    tbody.innerHTML = metrics.map(m => {
        tfLabels.push(m.timeframe);
        tfWinRates.push(m.win_rate);

        const pnlColor = m.net_pnl_pct >= 0 ? 'text-success' : 'text-danger';
        const pnlSign = m.net_pnl_pct >= 0 ? '+' : '';
        const dWrStr = m.diamond_total > 0 ? `<span class="fw-bold text-magenta">${m.diamond_win_rate}% (${m.diamond_tp_hits}/${m.diamond_total})</span>` : '<span class="text-muted">--</span>';

        return `
            <tr>
                <td class="text-center fw-bold text-warning">${m.timeframe}</td>
                <td class="text-center">${m.total_signals}</td>
                <td class="text-center text-success fw-bold">✔ ${m.tp_hits}</td>
                <td class="text-center text-danger fw-bold">✖ ${m.sl_hits}</td>
                <td class="text-center text-warning fw-bold">${m.win_rate}%</td>
                <td class="text-center ${pnlColor} fw-bold">${pnlSign}${m.net_pnl_pct}%</td>
                <td class="text-center">${dWrStr}</td>
                <td class="text-center">${m.status_badge}</td>
            </tr>
        `;
    }).join('');

    if (timeframeChart) {
        timeframeChart.data.labels = tfLabels;
        timeframeChart.data.datasets[0].data = tfWinRates;
        timeframeChart.update();
    }
}

function updateConfluenceMatrix(matrix) {
    const tbody = document.getElementById('confluenceMatrixTbody');
    if (!matrix || matrix.length === 0) {
        tbody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-muted">Analyzing market confluences...</td></tr>`;
        return;
    }

    tbody.innerHTML = matrix.slice(0, 8).map(item => {
        const isBuy = (item.direction === 'BUY');
        const dirStr = isBuy ? '<span class="badge bg-success text-white">🟢 LONG</span>' : '<span class="badge bg-danger text-white">🔴 SHORT</span>';
        const chgColor = item.chg_24h >= 0 ? 'text-success' : 'text-danger';

        const triggerStr = item.trigger_tfs && item.trigger_tfs.length > 0 ? item.trigger_tfs.map(t => `<span class="badge bg-info-subtle text-info border border-info me-1">${t}</span>`).join('') : '<span class="text-muted">--</span>';
        const confirmStr = item.confirm_tfs && item.confirm_tfs.length > 0 ? item.confirm_tfs.slice(0, 4).map(t => `<span class="badge bg-success-subtle text-success border border-success me-1">${t}</span>`).join('') : '<span class="text-muted">--</span>';

        return `
            <tr>
                <td class="text-center"><span class="badge bg-purple-subtle text-purple border border-purple">${item.grade}</span></td>
                <td class="fw-bold text-warning">${item.symbol}</td>
                <td class="text-end text-white">${item.price.toFixed(4)}</td>
                <td class="text-center ${chgColor}">${(item.chg_24h >= 0 ? '+' : '')}${item.chg_24h.toFixed(2)}%</td>
                <td class="text-center">${dirStr}</td>
                <td class="text-center">
                    <div class="progress bg-dark" style="height: 18px;">
                        <div class="progress-bar ${item.score >= 80 ? 'bg-success' : 'bg-warning'} fw-bold text-dark" style="width: ${item.score}%;">
                            ${item.score.toFixed(0)}%
                        </div>
                    </div>
                </td>
                <td class="text-center">${triggerStr}</td>
                <td class="text-center">${confirmStr}</td>
                <td class="text-center"><span class="badge bg-success-subtle text-success">MONITORED</span></td>
            </tr>
        `;
    }).join('');
}

function updateTradeHistory(trades) {
    allClosedTrades = trades || [];
    filterTradesTable();
}

function filterTradesTable() {
    const tbody = document.getElementById('tradesHistoryTbody');
    const searchVal = (document.getElementById('searchTradeInput').value || '').toUpperCase();
    const filterOutcome = document.getElementById('filterOutcomeSelect').value;

    let filtered = allClosedTrades.filter(t => {
        const matchSearch = t.symbol.toUpperCase().includes(searchVal);
        const matchOutcome = (filterOutcome === 'ALL') || (t.status === filterOutcome);
        return matchSearch && matchOutcome;
    });

    if (filtered.length === 0) {
        tbody.innerHTML = `<tr><td colspan="11" class="text-center py-4 text-muted">No matching trades found.</td></tr>`;
        return;
    }

    tbody.innerHTML = filtered.slice().reverse().map(t => {
        const isTp = (t.status === 'CLOSED_TP');
        const badge = isTp ? '<span class="badge bg-success">✔ TP +1.0%</span>' : '<span class="badge bg-danger">✖ SL -1.0%</span>';
        const pnlColor = isTp ? 'text-success' : 'text-danger';
        const dirBadge = t.direction === 'BUY' ? '<span class="text-success fw-bold">LONG</span>' : '<span class="text-danger fw-bold">SHORT</span>';

        const dur = t.duration_sec || 0;
        const durStr = `${Math.floor(dur / 60)}m ${dur % 60}s`;

        return `
            <tr>
                <td class="text-center text-muted">#${t.id}</td>
                <td class="fw-bold text-warning">${t.symbol}</td>
                <td class="text-center">${dirBadge}</td>
                <td class="text-center"><span class="badge bg-dark border border-secondary">${t.timeframe}</span></td>
                <td class="text-center">${badge}</td>
                <td class="text-center ${pnlColor} fw-bold">${(t.pnl_pct >= 0 ? '+' : '')}${t.pnl_pct.toFixed(1)}%</td>
                <td class="text-end text-muted">${t.entry_price.toFixed(4)}</td>
                <td class="text-end text-white fw-bold">${(t.exit_price || 0).toFixed(4)}</td>
                <td class="text-center text-muted small">${durStr}</td>
                <td class="text-center text-muted small">${(t.exit_time || '').replace('T', ' ').substring(11, 19)}</td>
                <td class="text-muted small text-truncate" style="max-width: 200px;">${t.reason || '--'}</td>
            </tr>
        `;
    }).join('');
}

/* ==========================================================================
   SETTINGS & CONTROLS
   ========================================================================== */

async function controlScanner(action) {
    try {
        await fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: action })
        });
        fetchLiveData();
    } catch (e) {
        console.error(e);
    }
}

async function saveSettings() {
    const tp = parseFloat(document.getElementById('inputTpPct').value) || 1.0;
    const sl = parseFloat(document.getElementById('inputSlPct').value) || 1.0;
    const sound = document.getElementById('switchSound').checked;
    const workers = parseInt(document.getElementById('inputWorkers').value) || 16;

    try {
        await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                tp_pct: tp,
                sl_pct: sl,
                sound_enabled: sound,
                max_workers: workers
            })
        });
        alert('✅ Settings saved successfully!');
        fetchLiveData();
    } catch (e) {
        console.error(e);
    }
}

async function clearTradeHistory() {
    if (!confirm('Are you sure you want to clear all trade history data?')) return;
    try {
        await fetch('/api/control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: 'clear_history' })
        });
        fetchLiveData();
    } catch (e) {
        console.error(e);
    }
}
