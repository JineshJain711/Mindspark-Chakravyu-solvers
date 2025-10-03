// Dashboard JavaScript functionality

let currentData = null;
let riskLevelChart = null;
let riskTypeChart = null;

function getSelectedFilters() {
    const riskLevels = Array.from(document.getElementById('riskLevelFilter').selectedOptions)
        .map(option => option.value);
    const riskTypes = Array.from(document.getElementById('riskTypeFilter').selectedOptions)
        .map(option => option.value);
    const timeRange = document.getElementById('timeRangeFilter').value;
    
    return {
        risk_levels: riskLevels,
        risk_types: riskTypes,
        time_range: timeRange
    };
}

async function refreshData() {
    showLoading();
    
    try {
        const filters = getSelectedFilters();
        const params = new URLSearchParams();
        
        filters.risk_levels.forEach(level => params.append('risk_levels', level));
        filters.risk_types.forEach(type => params.append('risk_types', type));
        params.append('time_range', filters.time_range);
        
        const response = await fetch(`/api/dashboard-data?${params}`);
        const data = await response.json();
        
        if (data.events) {
            currentData = data;
            updateMetrics(data);
            updateCharts(data);
            updateTable(data.events);
            updateLastUpdate();
        }
    } catch (error) {
        console.error('Error fetching data:', error);
        showError('Failed to load dashboard data');
    } finally {
        hideLoading();
    }
}

function updateMetrics(data) {
    document.getElementById('totalRisks').textContent = data.statistics.total_risks || 0;
    document.getElementById('highRisks').textContent = data.statistics.high_risks || 0;
    document.getElementById('mediumRisks').textContent = data.statistics.medium_risks || 0;
    document.getElementById('lowRisks').textContent = data.statistics.low_risks || 0;
    document.getElementById('avgSeverity').textContent = data.statistics.avg_severity || '0';
}

function updateCharts(data) {
    updateRiskLevelChart(data.statistics);
    updateRiskTypeChart(data.statistics.type_distribution);
}

function updateRiskLevelChart(stats) {
    const ctx = document.getElementById('riskLevelChart').getContext('2d');
    
    if (riskLevelChart) {
        riskLevelChart.destroy();
    }
    
    riskLevelChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['High Risk', 'Medium Risk', 'Low Risk'],
            datasets: [{
                data: [stats.high_risks, stats.medium_risks, stats.low_risks],
                backgroundColor: [
                    '#dc3545',
                    '#ffc107', 
                    '#28a745'
                ],
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.label}: ${context.raw} events`;
                        }
                    }
                }
            }
        }
    });
}

function updateRiskTypeChart(typeDistribution) {
    const ctx = document.getElementById('riskTypeChart').getContext('2d');
    
    if (riskTypeChart) {
        riskTypeChart.destroy();
    }
    
    const labels = Object.keys(typeDistribution);
    const data = Object.values(typeDistribution);
    const backgroundColors = generateColors(labels.length);
    
    riskTypeChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Number of Events',
                data: data,
                backgroundColor: backgroundColors,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Events'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Risk Type'
                    }
                }
            },
            plugins: {
                legend: {
                    display: false
                }
            }
        }
    });
}

function updateTable(events) {
    const tbody = document.getElementById('risksTableBody');
    tbody.innerHTML = '';
    
    events.slice(0, 10).forEach(event => {
        const row = document.createElement('tr');
        
        const riskBadge = `<span class="risk-badge risk-${event.risk_level.toLowerCase()}">${event.risk_level}</span>`;
        const severityBar = `<div class="progress" style="height: 8px;">
            <div class="progress-bar bg-${getSeverityColor(event.severity_score)}" 
                 style="width: ${event.severity_score}%"></div>
        </div>`;
        
        const time = new Date(event.created_at).toLocaleString();
        
        row.innerHTML = `
            <td title="${event.summary || ''}">${event.title}</td>
            <td>${riskBadge}</td>
            <td>${event.risk_type}</td>
            <td>
                ${severityBar}
                <small>${event.severity_score}/100</small>
            </td>
            <td>${event.impacted_entity}</td>
            <td><small>${getSourceName(event.rss_source)}</small></td>
            <td><small>${time}</small></td>
        `;
        
        tbody.appendChild(row);
    });
}

function getSeverityColor(score) {
    if (score >= 75) return 'danger';
    if (score >= 50) return 'warning';
    return 'success';
}

function getSourceName(url) {
    const sourceMap = {
        'economictimes': 'ET Auto',
        'hindustantimes': 'HT Auto', 
        'insideevs': 'InsideEVs',
        'autonews': 'Auto News',
        'theguardian': 'Guardian',
        'automotivedive': 'Auto Dive',
        'business-standard': 'Business Standard',
        'spglobal': 'S&P Global',
        'investing': 'Investing.com'
    };
    
    for (const [key, name] of Object.entries(sourceMap)) {
        if (url.includes(key)) {
            return name;
        }
    }
    
    return 'Other';
}

function generateColors(count) {
    const colors = [
        '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', 
        '#9966FF', '#FF9F40', '#FF6384', '#C9CBCF'
    ];
    return colors.slice(0, count);
}

function updateLastUpdate() {
    const now = new Date();
    document.getElementById('lastUpdate').textContent = now.toLocaleTimeString();
}

async function fetchNews() {
    try {
        const response = await fetch('/api/refresh-news');
        const result = await response.json();
        
        if (result.success) {
            showSuccess(result.message);
            refreshData();
        } else {
            showError(result.message);
        }
    } catch (error) {
        console.error('Error fetching news:', error);
        showError('Failed to fetch news');
    }
}

function showLoading() {
    // You can implement a loading spinner here
    console.log('Loading data...');
}

function hideLoading() {
    // Hide loading spinner
    console.log('Data loaded');
}

function showSuccess(message) {
    // Implement success notification
    alert('Success: ' + message);
}

function showError(message) {
    // Implement error notification  
    alert('Error: ' + message);
}

// Export functions for global access
window.refreshData = refreshData;
window.fetchNews = fetchNews;