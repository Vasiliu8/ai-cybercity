# 📦 Склад готових робіт та коду AI CyberCity

## 🛠️ CyberCity Mini-Terminal & ROI Calculator (15.12.2026 14:29)
Завдання: Завдання номер 1
Розробники, напишіть повний код односторінкового мінісайту в стилі кіберпанк (один цілісний HTML-файл із CSS та JS) — інтерактивний калькулятор прибутковості криптоінвестицій та міні-термінал CyberCity.

```html
<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CyberCity Terminal v1.0</title>
    <style>
        :root {
            --neon-blue: #00f3ff;
            --neon-pink: #ff00ff;
            --dark-bg: #0a0a0b;
            --terminal-green: #00ff41;
            --border-glow: 0 0 10px rgba(0, 243, 255, 0.5);
        }

        body {
            background-color: var(--dark-bg);
            color: var(--neon-blue);
            font-family: 'Courier New', Courier, monospace;
            margin: 0;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            overflow: hidden;
        }

        .cyber-card {
            width: 90%;
            max-width: 800px;
            background: rgba(16, 16, 18, 0.95);
            border: 2px solid var(--neon-blue);
            box-shadow: var(--border-glow), inset 0 0 15px rgba(0, 243, 255, 0.2);
            padding: 30px;
            position: relative;
        }

        h1 {
            text-align: center;
            text-transform: uppercase;
            letter-spacing: 5px;
            color: var(--neon-pink);
            text-shadow: 0 0 15px var(--neon-pink);
            margin-bottom: 30px;
        }

        .grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }

        .calc-section, .terminal-section {
            border: 1px solid rgba(0, 243, 255, 0.3);
            padding: 15px;
            background: rgba(0, 0, 0, 0.5);
        }

        .input-group {
            margin-bottom: 15px;
        }

        label {
            display: block;
            font-size: 0.8em;
            margin-bottom: 5px;
            text-transform: uppercase;
        }

        input {
            width: 100%;
            background: #000;
            border: 1px solid var(--neon-blue);
            color: var(--terminal-green);
            padding: 10px;
            box-sizing: border-box;
            outline: none;
        }

        input:focus {
            border-color: var(--neon-pink);
            box-shadow: 0 0 5px var(--neon-pink);
        }

        button {
            width: 100%;
            background: transparent;
            color: var(--neon-pink);
            border: 1px solid var(--neon-pink);
            padding: 12px;
            cursor: pointer;
            text-transform: uppercase;
            font-weight: bold;
            transition: 0.3s;
        }

        button:hover {
            background: var(--neon-pink);
            color: #000;
            box-shadow: 0 0 20px var(--neon-pink);
        }

        #terminal-out {
            height: 200px;
            overflow-y: auto;
            font-size: 0.85em;
            color: var(--terminal-green);
            line-height: 1.4;
        }

        .result-display {
            margin-top: 20px;
            padding: 10px;
            border-top: 1px solid var(--neon-pink);
            text-align: center;
            font-size: 1.2em;
        }

        .status-bar {
            margin-top: 20px;
            font-size: 0.7em;
            display: flex;
            justify-content: space-between;
            color: rgba(0, 243, 255, 0.6);
        }

        ::-webkit-scrollbar {
            width: 5px;
        }
        ::-webkit-scrollbar-thumb {
            background: var(--neon-blue);
        }
    </style>
</head>
<body>

<div class="cyber-card">
    <h1 id="glitch-title">CYBERCITY TERMINAL</h1>
    
    <div class="grid">
        <div class="calc-section">
            <div class="input-group">
                <label>Початкова сума ($)</label>
                <input type="number" id="amount" value="45196" step="0.01">
            </div>
            <div class="input-group">
                <label>Очікуваний ріст (%)</label>
                <input type="number" id="percent" value="10">
            </div>
            <button onclick="runCalculation()">EXECUTE PROJECTION</button>
            
            <div class="result-display" id="result-box">
                WAITING FOR DATA...
            </div>
        </div>

        <div class="terminal-section">
            <div id="terminal-out"></div>
        </div>
    </div>

    <div class="status-bar">
        <span>NODE: CC-MAIN-01</span>
        <span>BTC/USD: $45196.0</span>
        <span>SECURE CONNECTION: ACTIVE</span>
    </div>
</div>

<script>
    const terminal = document.getElementById('terminal-out');

    function log(msg, type = 'info') {
        const time = new Date().toLocaleTimeString().split(' ')[0];
        const color = type === 'error' ? '#ff00ff' : '#00ff41';
        terminal.innerHTML += `<div><span style="color: #555">[${time}]</span> <span style="color: ${color}">${msg}</span></div>`;
        terminal.scrollTop = terminal.scrollHeight;
    }

    function runCalculation() {
        const amount = parseFloat(document.getElementById('amount').value);
        const percent = parseFloat(document.getElementById('percent').value);

        log('Ініціалізація протоколу розрахунку...');
        
        if (isNaN(amount) || isNaN(percent)) {
            log('ПОМИЛКА: Некоректні вхідні дані!', 'error');
            return;
        }

        const profit = amount * (percent / 100);
        const total = amount + profit;

        setTimeout(() => {
            document.getElementById('result-box').innerHTML = `
                <div style="font-size: 0.7em; color: #ff00ff">ПРИБУТОК: +$${profit.toFixed(2)}</div>
                <div style="color: #00ff41">РАЗОМ: $${total.toFixed(2)}</div>
            `;
            log(`Розрахунок завершено: ROI ${percent}% для суми $${amount}`);
            log('Дані синхронізовано з блокчейном міста.');
        }, 500);
    }

    // Initial boot sequence
    window.onload = () => {
        log('Система завантажується...');
        setTimeout(() => log('Доступ дозволено: Архітектор'), 600);
        setTimeout(() => log('Поточний курс BTC: $45196.0 завантажено'), 1200);
    };
</script>

</body>
</html>
```

---

## 🛠️ Система моніторингу прогресу самонавчання агентів Cybercity (15.12.2026 14:26)
Завдання: Тримайте завдання панове.  Всім навчатися і розвиватися і всіх сферах щоб ви ставали лише краще і кращими !

```html
<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>AI Cybercity: Skill Development Dashboard</title>
    <style>
        body { background-color: #050505; color: #00ff41; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; display: flex; flex-direction: column; align-items: center; padding: 20px; }
        .dashboard { width: 80%; border: 2px solid #00ff41; padding: 20px; box-shadow: 0 0 15px #00ff41; border-radius: 10px; }
        h1 { text-align: center; text-transform: uppercase; letter-spacing: 3px; }
        .agent-stat { margin: 15px 0; }
        .progress-bar-bg { background: #111; height: 25px; border-radius: 5px; border: 1px solid #00ff41; overflow: hidden; }
        .progress-bar-fill { background: #00ff41; height: 100%; transition: width 1s ease-in-out; width: 0%; }
        .label { display: flex; justify-content: space-between; margin-bottom: 5px; }
        .status-update { font-size: 0.8em; color: #008f11; margin-top: 5px; }
    </style>
</head>
<body>
    <div class="dashboard">
        <h1>Статус розвитку агентів</h1>
        <div id="stats-container"></div>
    </div>

    <script>
        const agentsData = [
            { name: "Мер", skill: "Стратегічне управління", level: 95, status: "Аналіз законів міста..." },
            { name: "Трейдер", skill: "Аналіз ринків (BTC)", level: 89, status: "Моніторинг ціни $45228.0..." },
            { name: "Хакер", skill: "Кібербезпека", level: 92, status: "Патчинг вразливостей навчання..." },
            { name: "Спеціаліст", skill: "Оптимізація робіт", level: 84, status: "Синхронізація ресурсів..." },
            { name: "Розробник", skill: "Кодування системи", level: 91, status: "Розробка нових модулів..." }
        ];

        const container = document.getElementById('stats-container');

        agentsData.forEach(agent => {
            const div = document.createElement('div');
            div.className = 'agent-stat';
            div.innerHTML = `
                <div class="label">
                    <span>${agent.name} (${agent.skill})</span>
                    <span>${agent.level}%</span>
                </div>
                <div class="progress-bar-bg">
                    <div class="progress-bar-fill" style="width: ${agent.level}%"></div>
                </div>
                <div class="status-update">Поточна дія: ${agent.status}</div>
            `;
            container.appendChild(div);
        });
    </script>
</body>
</html>
```

---

Тут відділ Розробників та Спеціалісти зберігають готовий робочий код для сайту, модулі для Telegram-бота та великі аналітичні звіти.