// Main JavaScript for the Expense Tracker Application

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Format currency inputs
    document.querySelectorAll('.currency-input').forEach(function(element) {
        element.addEventListener('blur', function() {
            const value = parseFloat(this.value.replace(/[^0-9.]/g, ''));
            if (!isNaN(value)) {
                this.value = value.toLocaleString('en-IN', {
                    maximumFractionDigits: 2,
                    minimumFractionDigits: 2
                });
            }
        });
    });

    // Handle form submissions with loading state
    document.querySelectorAll('form').forEach(form => {
        form.addEventListener('submit', function() {
            const submitBtn = this.querySelector('button[type="submit"]');
            if (submitBtn) {
                const originalText = submitBtn.innerHTML;
                submitBtn.disabled = true;
                submitBtn.innerHTML = `
                    <span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span>
                    Processing...
                `;
                
                // Revert button state if form submission fails
                setTimeout(() => {
                    if (!form.checkValidity()) {
                        submitBtn.disabled = false;
                        submitBtn.innerHTML = originalText;
                    }
                }, 5000);
            }
        });
    });

    // Handle delete confirmation
    document.querySelectorAll('.btn-delete').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            if (confirm('Are you sure you want to delete this item? This action cannot be undone.')) {
                const form = this.closest('form');
                if (form) form.submit();
                else window.location.href = this.href;
            }
        });
    });

    // Initialize charts if on dashboard
    if (document.getElementById('categoryChart') || document.getElementById('monthlyChart')) {
        initializeCharts();
    }
});

// Initialize charts
function initializeCharts() {
    // Category Chart (Doughnut)
    const categoryCtx = document.getElementById('categoryChart');
    if (categoryCtx) {
        const now = new Date();
        const monthStart = new Date(now.getFullYear(), now.getMonth(), 1);
        const monthEnd = new Date(now.getFullYear(), now.getMonth() + 1, 0);
        const fmt = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
        const startStr = fmt(monthStart);
        const endStr = fmt(monthEnd);

        fetch(`/api/expenses?per_page=1000&start_date=${startStr}&end_date=${endStr}`)
            .then(r => {
                if (!r.ok) throw new Error(`HTTP ${r.status}`);
                return r.json();
            })
            .then(data => {
                const totals = {};
                const items = Array.isArray(data.items) ? data.items : [];
                for (const e of items) {
                    const cat = e.category || 'Uncategorized';
                    const amt = parseFloat(e.amount) || 0;
                    totals[cat] = (totals[cat] || 0) + amt;
                }

                const labels = Object.keys(totals);
                const values = labels.map(k => Math.round((totals[k] + Number.EPSILON) * 100) / 100);

                const backgroundColors = [
                    '#4e73df', '#1cc88a', '#36b9cc', '#f6c23e', '#e74a3b', '#6f42c1', '#fd7e14'
                ];

                const chart = Chart.getChart(categoryCtx) || new Chart(categoryCtx, {
                    type: 'doughnut',
                    data: {
                        labels: [],
                        datasets: [{
                            data: [],
                            backgroundColor: backgroundColors,
                            hoverBackgroundColor: [
                                '#2e59d9', '#17a673', '#2c9faf', '#dda20a', '#be2617', '#5a32a3', '#d66a0a'
                            ],
                            hoverBorderColor: 'rgba(234, 236, 244, 1)'
                        }]
                    },
                    options: {
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { position: 'right' },
                            tooltip: {
                                callbacks: {
                                    label: function(context) {
                                        const label = context.label || '';
                                        const value = context.raw || 0;
                                        const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                        const percentage = total ? Math.round((value / total) * 100) : 0;
                                        return `${label}: ₹${value.toLocaleString()} (${percentage}%)`;
                                    }
                                }
                            }
                        },
                        cutout: '70%'
                    }
                });

                chart.data.labels = labels.length ? labels : ['No Data'];
                chart.data.datasets[0].data = values.length ? values : [1];
                chart.update();
            })
            .catch(err => {
                const chart = Chart.getChart(categoryCtx) || new Chart(categoryCtx, {
                    type: 'doughnut',
                    data: {
                        labels: ['No Data'],
                        datasets: [{
                            data: [1],
                            backgroundColor: ['#dddfeb']
                        }]
                    },
                    options: {
                        maintainAspectRatio: false,
                        plugins: { legend: { position: 'right' } },
                        cutout: '70%'
                    }
                });
                chart.update();
                console.error('Failed to load categories:', err);
            });
    }

    // Monthly Trend Chart (Bar/Line)
    const monthlyCtx = document.getElementById('monthlyChart');
    if (monthlyCtx) {
        fetch('/api/chart_data')
            .then(response => response.json())
            .then(data => {
                new Chart(monthlyCtx, {
                    type: 'bar',
                    data: {
                        labels: data.months,
                        datasets: [{
                            label: 'Monthly Spending',
                            data: data.amounts,
                            backgroundColor: 'rgba(78, 115, 223, 0.8)',
                            borderColor: 'rgba(78, 115, 223, 1)',
                            borderWidth: 1,
                            borderRadius: 4,
                            maxBarThickness: 30,
                        }]
                    },
                    options: {
                        maintainAspectRatio: false,
                        responsive: true,
                        scales: {
                            y: {
                                beginAtZero: true,
                                grid: {
                                    display: true,
                                    drawBorder: false
                                },
                                ticks: {
                                    callback: function(value) {
                                        return '₹' + value.toLocaleString();
                                    }
                                }
                            },
                            x: {
                                grid: {
                                    display: false,
                                    drawBorder: false
                                },
                                ticks: {
                                    maxRotation: 45,
                                    minRotation: 45
                                }
                            }
                        },
                        plugins: {
                            legend: {
                                display: false
                            },
                            tooltip: {
                                callbacks: {
                                    label: function(context) {
                                        return 'Spent: ₹' + context.raw.toLocaleString();
                                    }
                                }
                            }
                        }
                    }
                });
            })
            .catch(error => {
                console.error('Error loading chart data:', error);
                monthlyCtx.closest('.card').innerHTML = `
                    <div class="alert alert-warning m-0">
                        <i class="fas fa-exclamation-triangle me-2"></i>
                        Could not load chart data. Please try again later.
                    </div>`;
            });
    }
}

// Format numbers with Indian numbering system
function formatIndianCurrency(amount) {
    return '₹' + parseFloat(amount).toLocaleString('en-IN', {
        maximumFractionDigits: 2,
        minimumFractionDigits: 2
    });
}

// Toggle password visibility
function togglePassword(inputId) {
    const input = document.getElementById(inputId);
    const icon = document.querySelector(`[onclick="togglePassword('${inputId}')"]`);
    
    if (input.type === 'password') {
        input.type = 'text';
        icon.classList.remove('fa-eye');
        icon.classList.add('fa-eye-slash');
    } else {
        input.type = 'password';
        icon.classList.remove('fa-eye-slash');
        icon.classList.add('fa-eye');
    }
}

// Handle file upload preview
function previewImage(input, previewId) {
    const preview = document.getElementById(previewId);
    const file = input.files[0];
    const reader = new FileReader();

    reader.onloadend = function() {
        preview.src = reader.result;
        preview.style.display = 'block';
    }

    if (file) {
        reader.readAsDataURL(file);
    } else {
        preview.src = '';
        preview.style.display = 'none';
    }
}

// Add animation to elements when they come into view
function animateOnScroll() {
    const elements = document.querySelectorAll('.animate-on-scroll');
    
    elements.forEach(element => {
        const elementPosition = element.getBoundingClientRect().top;
        const screenPosition = window.innerHeight / 1.2;
        
        if (elementPosition < screenPosition) {
            element.classList.add('fade-in');
        }
    });
}

// Run animation on scroll
window.addEventListener('scroll', animateOnScroll);


// Initialize animations and load prediction data on page load
document.addEventListener('DOMContentLoaded', function() {
    animateOnScroll();
});

// Export functions to global scope
window.ExpenseTracker = {
    formatCurrency: formatIndianCurrency,
    togglePassword: togglePassword,
    previewImage: previewImage
};
