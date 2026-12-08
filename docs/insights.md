# Insights and recommendations

Every number below comes from `docs/query_results.md` (SQL on PostgreSQL) or from the Power BI report.
Data covers hub dates 1 Jan 2025 – 30 Nov 2026.

This project uses fictional data generated with Python. It does not contain any real company data.

---

## 1. Ramadan is the busiest time of the year, and service drops when it peaks

- In the last 10 days of Ramadan 2026 the network handled **7,424 shipments a day**. A normal day averages **3,596** (Q05, Q04).
- Across Ramadan, first-day delivery fell to **70.4%**, compared with **81.0%** on normal days (Q04).
- During Ramadan, first attempts before 3 pm succeeded about **76%** of the time. From 3 pm onward the rate was about **80.6%** (Q14).

**Recommendation:** bring peak-support drivers in from the middle of Ramadan, not only in the last week. Move delivery capacity into the evening (7–11 pm), when customers are at home.

## 2. "COD first" works, but prepaid customers pay for it in salary week

- In salary week (days 1–7), **97.3%** of COD shipments were attempted on their first day at the station, against **82.5%** of prepaid shipments (Q12).
- As a result, prepaid first-day delivery drops to **70.5%** in salary week. COD stays at **81.3%** (Q12).
- Salary week averages about **4,850** shipments a day. The month end averages about **3,260** (Q03).

**Recommendation:** plan extra drivers for days 1–7 of every month. Salary week is a predictable peak, just like Ramadan.

## 3. One outsourced vendor pulls the network down

- **Darb Logistics** drivers succeed on **79.3%** of first attempts. That's **5.6 points below** the network and 7.7 points below company drivers (**87.0%**) (Q23).
- Darb handled **467K** first attempts, so this gap affects a large number of customers.

**Recommendation:** put every vendor on a monthly scorecard with a minimum first-attempt success rate. Move volume from Darb to Wasl Transport (85.7%) and Masar Fleet (85.0%) until Darb improves.

## 4. Small one-driver stations return the most shipments

- **Unaizah Central (10.7%)** and **Al Baha Central (10.1%)** return about twice as many shipments as the network average. Buraidah North, Jubail North and Arar follow at 8.1–8.7% (Q09).
- These stations have one driver and no peak support, so busy days spill over and shipments run out of their 7-day window.

**Recommendation:** give regional and local stations a shared backup driver for salary week, Ramadan and White Friday.

## 5. Al Khumrah (Jeddah) has an address problem

- At **JED02 Al Khumrah**, **33.9%** of failed attempts are "wrong or incomplete address". The network rate is **15.0%** (Q18).
- It's also among the weakest stations for first-day delivery (Delivery Performance page).

**Recommendation:** before dispatch, ask customers in this area to confirm their address by sharing a location pin. Work with the main merchants to make the address fields on their checkout pages mandatory.

## 6. Half of all failures happen because the customer can't be reached

- **Customer not answering (28.8%)** and **customer not available (20.5%)** together cause **49.3%** of failed attempts (Q17).

**Recommendation:** send customers a message on the morning of delivery with a time window and a reschedule link. That's cheaper than a second trip.

## 7. Cash is moving to card, but a few drivers hold the cash back

- **POS (card) share** of COD rose from **58.1%** (Jan 2025) to **71.5%** (Nov 2026) (Q27).
- **95.0%** of cash orders are deposited on the next banking day (Q28).
- **9 drivers** hand over cash short on **17–18%** of their cash orders, while most drivers do so on 1–3%. They take about **16 days** on average to clear the difference (Q30).
- At the cut-off date, 7 of them still owed a combined **SAR 26,354**, with the oldest balance **88 days** old (Q29).

**Recommendation:** send a daily list of short handovers to station supervisors. Stop assigning COD to a driver whose balance is unpaid after 3 days. Keep pushing card payment at the door.

---

## Year over year (Jan–Nov 2026 vs Jan–Nov 2025, Power BI Overview)

- COD collected: **SAR 119.50M**, **▲11.3%**
- Delivery success: **94.7%**, ▼0.2 pts
- First-day delivery: **78.6%**, ▼1.8 pts
- Return rate: **5.3%**, ▲0.2 pts

Volume and COD grew, but first-day delivery slipped. The network is growing faster than its delivery capacity, which brings insights 1, 2 and 4 together.
