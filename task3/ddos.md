 Task 3 – Web Server Log File Analysis (DDoS Detection)

Log File
- File: [g_ghvdeladze_47631_server.log](./g_ghvdeladze_47631_server.log)
- Total lines: 85,140
- Time range: 2024-03-22 18:00:01 – 2024-03-22 19:00:59 (+04:00)

## Methodology
1. Parsed log entries (IP, timestamp, HTTP method, status code, etc.)
2. Calculated **requests per minute**
3. Fitted a **Linear Regression** model to capture the normal traffic trend
4. Detected anomalies using residual analysis  
   → An entry is considered anomalous if |residual| > 2.8 × standard deviation of residuals

## Detected DDoS Time Interval(s)
**2024-03-22 18:08:00 – 2024-03-22 18:12:59**  
(approximately **5 minutes**)

### Most extreme minutes (by request count and residual)

| Time                 | Requests | Residual   |
|----------------------|----------|------------|
| 2024-03-22 18:08:00 | 11,035  | 8,712.46  |
| 2024-03-22 18:09:00 | 10,745  | 8,464.59  |
| 2024-03-22 18:11:00 | 9,030   | 6,833.85  |
| 2024-03-22 18:12:00 | 8,920   | 6,765.97  |

## Visualizations

### Requests per Minute
![Requests per Minute](./requests_per_minute.png)

### Linear Regression + Detected Anomalies
![Regression Analysis & Anomalies](./regression_anomalies.png)

## Conclusion
The log shows one clear burst of suspicious activity between **18:08 and 18:12**, where the request rate reached extremely high values (over 10,000 requests per minute), far exceeding the linear trend.  
Outside this short window, traffic remained relatively stable (mostly 200–1,500 requests per minute).

This pattern — combined with the very high residual values — strongly indicates a **DDoS-like flood** during that 5-minute period.

## Code Used
Full analysis script (Python / pandas / scikit-learn / matplotlib):  
[ddos_analysis.py](./ddos_analysis.py)  
(or refer to the original Colab notebook if submitted)

---
Prepared in Tbilisi, 2025

Main code fragments:

Log Parsing Fragment:
# Log parsing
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
            continue
df = pd.DataFrame(data)


Regression Analysis Fragment:

# Regression + Anomalies
X = rpm['minutes_since_start'].values.reshape(-1, 1)
y = rpm['requests'].values

model = LinearRegression()
model.fit(X, y)
predicted = model.predict(X)

residuals = y - predicted
std_res = np.std(residuals)
threshold = 2.8 * std_res

anomalies = rpm[np.abs(residuals) > threshold].copy()
anomalies['residual'] = residuals[np.abs(residuals) > threshold]
