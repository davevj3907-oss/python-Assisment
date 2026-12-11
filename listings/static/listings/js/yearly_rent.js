document.addEventListener('DOMContentLoaded', function () {
    const btn = document.getElementById('yearly-rent-btn');
    const output = document.getElementById('yearly-rent-output');

    if (!btn || !output) {
        return;
    }

    btn.addEventListener('click', function () {
        const yearly = Number(btn.dataset.rent) * 12;
        output.textContent = 'Yearly Rent: ₹' + yearly.toLocaleString('en-IN');
    });
});
