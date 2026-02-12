import re
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
from sklearn.linear_model import LinearRegression

print("=== DDoS Analysis on g_ghvdeladze_47631_server.log ===")

# --------------------------------------
# 1. Read the file
# --------------------------------------

FILENAME = 'g_ghvdeladze_47631_server.log'

try:
    with open(FILENAME, 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f if line.strip()]
    print(f"Read {len(lines)} lines")
except FileNotFoundError:
    print(f"Error: File '{FILENAME}' not found. Upload it to the current directory.")
    raise
except Exception as e:
    print(f"File reading error: {e}")
    raise

# --------------------------------------
# 2. Parse the log (based on the log format)
# --------------------------------------

data = []
pattern = r'^(\S+) - - \[(.*?)\] "(.*?)" (\d{3}) (\d+) "(.*?)" "(.*?)" (\d+)$'

for line in lines:
    match = re.match(pattern, line)
    if match:
        ip, ts_str, request, status, size, referer, ua, time_taken = match.groups()
        try:
            ts = datetime.strptime(ts_str, '%Y-%m-%d %H:%M:%S%z')
            method = request.split(' ', 1)[0] if ' ' in request else 'UNKNOWN'
            data.append({
                'timestamp': ts,
                'ip': ip,
                'method': method,
                'status': int(status),
                'size': int(size),
                'time_taken_ms': int(time_taken)
            })
        except ValueError:
            continue  # Skip invalid lines

if not data:
    print("Parsing failed — check regex or log format")
    raise ValueError("No data parsed")

df = pd.DataFrame(data)
print(f"Parsed {len(df)} lines")
print("Time range:", df['timestamp'].min(), "–", df['timestamp'].max())

# --------------------------------------
# 3. Requests per minute
# --------------------------------------

df = df.sort_values('timestamp')
df['minute'] = df['timestamp'].dt.floor('min')

rpm = df.groupby('minute').size().reset_index(name='requests')
rpm['minutes_since_start'] = (rpm['minute'] - rpm['minute'].min()).dt.total_seconds() / 60

print("\nTop 8 minutes by requests:")
print(rpm.nlargest(8, 'requests')[['minute', 'requests']])

# Plot 1: Requests per minute
plt.figure(figsize=(14, 5))
plt.plot(rpm['minute'], rpm['requests'], marker='.', linestyle='-', linewidth=1)
plt.title("Requests per Minute")
plt.xlabel("Time")
plt.ylabel("Requests")
plt.grid(True, alpha=0.3)
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig('requests_per_minute.png', dpi=140)
plt.show()

# --------------------------------------
# 4. Linear Regression + Anomalies
# --------------------------------------

X = rpm['minutes_since_start'].values.reshape(-1, 1)
y = rpm['requests'].values

model = LinearRegression()
model.fit(X, y)
predicted = model.predict(X)

residuals = y - predicted
std_res = np.std(residuals)
threshold = 2.8 * std_res  # Adjust if needed (e.g., 2.0, 3.0, 3.5)

anomalies = rpm[np.abs(residuals) > threshold].copy()
anomalies['residual'] = residuals[np.abs(residuals) > threshold]

print(f"\nAnomalous minutes (residual > {threshold:.1f}): {len(anomalies)}")
if not anomalies.empty:
    print(anomalies[['minute', 'requests', 'residual']].round(2))

# Plot 2: Regression + Anomalies
plt.figure(figsize=(14, 5))
plt.scatter(rpm['minutes_since_start'], y, s=40, alpha=0.7, label='Actual')
plt.plot(rpm['minutes_since_start'], predicted, color='red', lw=2, label='Trend')
if not anomalies.empty:
    plt.scatter(anomalies['minutes_since_start'], anomalies['requests'],
                color='darkgreen', s=100, edgecolor='black', label='Anomaly')
plt.title("Linear Regression + Possible DDoS Anomalies")
plt.xlabel("Minutes since start")
plt.ylabel("Requests")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('regression_anomalies.png', dpi=140)
plt.show()

# --------------------------------------
# 5. Group intervals
# --------------------------------------

if not anomalies.empty:
    anomalies = anomalies.sort_values('minute')
    intervals = []
    start = None
    prev = None

    for _, row in anomalies.iterrows():
        curr = row['minute']
        if start is None:
            start = curr
        elif (curr - prev).total_seconds() > 120:  # > 2 min gap
            intervals.append((start, prev))
            start = curr
        prev = curr

    if start is not None:
        intervals.append((start, prev))

    print("\nPossible DDoS intervals:")
    for i, (s, e) in enumerate(intervals, 1):
        duration = (e - s).total_seconds() / 60 + 1
        print(f"  {i}. {s.strftime('%Y-%m-%d %H:%M')} – {e.strftime('%Y-%m-%d %H:%M')}   ({duration:.0f} minutes)")
else:
    print("\nNo significant anomalies detected with this threshold.")

print("\nCompleted.")
print("Saved plots:")
print("  • requests_per_minute.png")
print("  • regression_anomalies.png")