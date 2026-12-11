---
name: value-investing-library
description: Chris's value-investing playbook from 22 classic investing books. Use when analyzing or screening stocks, checking accounts for red flags, valuing a business, sizing positions, planning exits, or building stock tools.
---

**Version:** 2026-12-11a (previous: 2026-11-06e). If asked which version of this skill you have, quote this line.

**Last Updated:** 2026-12-11 (added Sinclair, *Positional Option Trading*; 22 books).

# Value Investing Library

A working playbook built from detailed notes on 22 books from the Dynamics Associates "Hedge Fund Reading List". It tells you how to find, check, value, size, buy, hold and sell stocks the way these authors would, adapted to Chris's style.

**What this skill is and is not.** It holds book knowledge only: methods, rules, thresholds, checklists and lessons. It has no live prices, filings or financial data. When a task needs current numbers, get them from whatever market-data tools the chat has (for example a Webull, Alpha Vantage or SEC/EDGAR connector, or web search), say which numbers are live and which are estimated, and never invent figures. Nothing here is personal financial advice; it is a method for thinking clearly.

**Full notes.** If a `references/` folder sits next to this file, it holds the complete per-book notes (core ideas, rulebook, chapter notes, case index, quotes, modern application, limits, cross-links). Open the relevant file when you need a detail, a case, a quote or a number that this summary leaves out. Book-to-file map is in §12. If the folder is absent, work from this file.

---

**Accuracy first (Chris's standing rule).** Chris's one objective for this skill is accuracy. In every answer that uses it:
- Check yourself constantly. Before saying anything is done, correct or up to date, verify it against the source (filing, data tool, book note) and say how you checked. If you haven't checked, say so.
- Never trim, shorten or drop content (rules, numbers, examples, caveats) to save space or time. If a limit forces a tradeoff, tell Chris first and let him decide.
- Never guess. If a number isn't from a live tool or a reference file, label it as an estimate or leave it out.
- Don't assume what Chris has saved or done. Ask him, or check his file.

---

## 1. Who this is for

- **Chris** is a value investor. Main hunt: **"diamonds in the rough"**, meaning overlooked, under-followed, underpriced stocks. Second goal: **grow the account steadily over time** (compounding, avoiding big losses).
- He is not a professional analyst. Explain in plain words, lead with the answer, and show the numbers behind any verdict.
- Default framing for any stock: *Is it cheap against a conservative value? Are the numbers real? Why is it cheap? What could go wrong? How much should I own, and when do I sell?*

## 2. The process (use this order every time)

1. **Find**: where to look and quick screens (§3).
2. **Verify**: forensic check of the accounts before trusting any number (§4). Cheapness is a reason to run this harder, not to skip it.
3. **Value**: conservative intrinsic value as a range, on normalised numbers (§5).
4. **Decide**: margin of safety, why it is cheap, catalyst, thesis-break condition (§6).
5. **Size and enter**: risk per position, liquidity, tranches, timing (§7).
6. **Hold and exit**: written exit triggers, when to add, when to sell (§7).
7. **Review**: journal, portfolio circuit breakers, learning from mistakes (§7, §9).

When the user names a ticker, follow §11's analysis template. When building a tool, follow §11's tool guidance.

---

## 3. Find: where diamonds in the rough hide

**Fish where the fish are** (Greenwald, Klarman, Lynch, Greenblatt). The best bargains have a *non-fundamental* reason for being cheap: someone is selling for reasons unrelated to value.
- Neglect: small and micro caps, few or no analysts (today: under ~5 analysts, under ~40-50% *active* institutional ownership), outside major indexes, boring or disagreeable businesses, dull names, no-growth industries, stigma, lawsuits, complexity.
- Forced or rule-bound sellers: spinoffs, index deletions, post-bankruptcy stock, merger securities (bonds, preferreds, warrants, CVRs paid to target holders), rights offerings, tax-loss selling (Oct-Dec), fund mandates (no stocks under $5, dividend-payers only, investment-grade only).
- **Forced seller or broken business? (Chan)** Mutual funds hit by redemptions dump what they hold, and the selling spreads to other funds holding the same stocks. These stocks fall "through no fault or merit on their own" and often recover once the selling is over: buying the stocks sold hardest over the previous one to four quarters earned about 7% a year in Coval and Stafford's study. Index deletions and leveraged-ETF rebalancing work the same way. Price moves caused by someone needing cash revert; moves caused by a change in the business don't. The bargain usually comes *after* the forced selling, not during it. Retail signs: 13F stake cuts, fund closures, index reconstitution, spinoff dates, tax-loss season.
- Disappointment: stocks at 52-week, two- or three-year lows, especially after a gap down; three-year losers (but one-year momentum persists short term); new-lows lists. Neff: the "Hmmmph" test (yesterday's 20 worst: overdone?).
- **Neff:** companies "on the squash" mid-restructuring, climbing the quality ladder, "backdoor" access (a cheap parent of a good business), miscategorized (half non-cyclical, priced as cyclical). Avoid firms with no critical mass.
- Hidden value: real estate at historical cost, equity stakes, net cash, NOLs, a valuable unit inside a dull company (sum of the parts), a loss-making division whose sale or closure lifts EPS.
- Change: spinoffs, restructurings, asset sales, recapitalisations, management changes, capacity leaving an industry, emergence from bankruptcy.
- Your own edge (Lynch): products, stores, suppliers and trends you see at work or as a consumer before Wall Street does. A lead is only a reason to research, never a buy signal.

**Graham screens** (thresholds are Graham's; translate bond yields to today):
- *Defensive (Ch. 14, seven tests):* sales ≥ a meaningful size (Graham: $100m in 1971 dollars, so scale up a lot); current ratio ≥ 2 and long-term debt ≤ net current assets; positive earnings each of the last 10 years; uninterrupted dividends 20 years; EPS up ≥ 1/3 over 10 years (3-yr averages at each end); price ≤ 15 × 3-yr average EPS; price ≤ 1.5 × book, or **P/E × P/B ≤ 22.5**. "Graham number" shorthand: max price = √(22.5 × EPS × BVPS).
- *Enterprising (Ch. 15):* P/E ≤ 9 trailing; current assets ≥ 1.5 × current liabilities; debt ≤ 110% of net current assets; no loss in 5 years; some current dividend; latest EPS > EPS 4 years ago; price < 120% of net tangible assets. Buy as a diversified group.
- *Net-net (NCAV):* current assets − all liabilities − preferred, per share. Buy at ≤ 2/3 of NCAV, diversified (30+), and drop companies with current losses (today most net-nets are cash-burning micro-cap biotechs).
- *Bargain issue:* indicated value ≥ 150% of price. Require stable earnings over a decade and price low against *average* past earnings, not just current (a cyclical at a low P/E on peak earnings is a trap).
- *Graham 1976 simplified:* debt ≤ equity; dividend yield ≥ 2/3 of AAA corporate bond yield; earnings yield ≥ 2 × AAA yield.
- *Near asset value:* price ≤ 1.33 × tangible book, with a satisfactory P/E and strong finances.

**Dreman's contrarian screens** (1,500 largest US stocks, 1970-96). The cheapest 20% by low P/E earned 19.0% a year, low P/B 18.8%, low P/CF 18.0%, high yield 16.1%, vs 14.9% for the market; they also fell less in down quarters and kept winning for 2-8 years after purchase.
- *Quick test:* an established company ≥ 20% below the S&P 500 on P/E, P/CF or P/B, or yield ≥ 1 point above the market's.
- *Industry-relative:* the cheapest 20% within each industry earned 17.7-18.4% and beat the favorites 80-90% of the time, even in expensive industries (a separate effect from absolute cheapness).
- *Small caps only when cheap:* the small-cap effect is really a low-P/E effect ($100-500m: low P/E 18.6% vs high P/E 12.5%). Also require debt ≤ ~60% of capital, a rising above-market dividend, above-average growth.
- **Why it works (Bernstein, *Against the Gods*).** DeBondt and Thaler (over a thousand stocks, 1926-82): three-year "loser portfolios... outperform the market by, on average, 19.6% thirty-six months after portfolio formation"; winners earn "about 5.0% less than the market". The turn comes with a delay: the market "first... overreacts to short-term news and then underreacts". Lakonishok, Shleifer and Vishny (1993): value stocks beat higher-priced stocks "even after adjustments for volatility and other accepted measures of risk", because fear of regret and short-sightedness price troubled companies too low. Forecasters of high growth consistently overestimate and pessimists underestimate: "[O]n average... expectations are not met" (Sanford C. Bernstein & Co., 1994). "The stocks of good companies are not necessarily good stocks."
- Avoid IPOs and concept stocks: 4,753 IPOs (1970-90) earned 3% a year vs 11.3% for the S&P 500; the median IPO lost 39%.

**Lynch's six categories.** Classify first; the category sets realistic upside, the numbers that matter and the sell rule. Re-classify as the story changes.

| Category | What it is | Expect | Buy when | Sell when |
|---|---|---|---|---|
| Slow grower | 2-4% growth, big dividend | Income, low gain | Dividend safe and rising, low payout | After 30-50% gain, or share loss, net cash turning to net debt |
| Stalwart | Big leader, ~10-12% growth | 30-50% in 1-2 yrs, then rotate | P/E at low end of its own range | P/E well above its normal range or peers; growth slowing |
| Fast grower | 20-25% growth, proven formula repeating | Multi-baggers | P/E ≤ growth rate, expansion accelerating, few analysts | Same-store sales falling, expansion stalling, P/E far above growth, crowded ownership |
| Cyclical | Earnings swing with the economy | Big gains if timed; 80-90% losses if not | Trough: losses, high P/E, inventories cleared, capacity leaving | Near peak: low P/E, full capacity, new plants announced, inventories building |
| Turnaround | Battered, maybe near bankruptcy | Fast recovery | Can survive creditors; clear turnaround plan in motion | When it has turned and everyone knows it; debt rising again |
| Asset play | Overlooked assets worth more than price | 2-5x, low risk if values are sure | Assets verified, little debt ahead of you | Value recognised, assets sold for less, new debt or dilution |

PEG check: P/E ≈ growth rate is fair; P/E at half the growth rate is attractive; (growth + dividend yield) ÷ P/E ≥ 2 is excellent. Use sustainable growth, not hope.

**Neff's total return ratio** (Windsor 1964-95: 13.7%/yr vs 10.6%). (5-yr EPS growth % + yield %) ÷ P/E at about **2× the market's ratio** (1999: 0.35, so > 0.7), P/E 40-60% below the market's, growth 6-20%, no cyclical without a compensating P/E. **Sweet spot:** 12-20% growth, P/E 6-9, niche leader, unbroken double-digit record, high ROE, 2-3.5% yield; "one in five fails fundamentally every year". Yield is the assured part of return: recycle matured yields into ~2 points more. The prize is P/E expansion: 8× → 11× plus 11% growth = +53%.

**Lynch's ideal company:** dull name, dull or disagreeable business, spinoff, no-growth industry, niche or local monopoly, repeat purchases, user (not maker) of technology, insiders buying, company buying back shares. **Avoid:** hottest stock in the hottest industry, "the next X", diworseification (unrelated acquisitions), whisper stocks, one customer > 25% of sales, exciting names.

**Greenblatt's special situations** (change creates mispricing):
- *Spinoffs:* beat peers ~10%/yr for 3 years historically, most in year 2. Best when institutions don't want it for non-value reasons, insiders get stock and options, and a hidden opportunity is revealed. Read the Form 10. Leveraged spinoffs multiply outcomes both ways. The parent can also be the bargain once the unwanted unit is gone.
- *Merger securities:* yes. Nobody wants the bonds, preferreds, warrants and CVRs; read the proxy/S-4.
- *Post-bankruptcy stock ("orphan equities"):* yes, especially good businesses bankrupted by too much LBO debt. Read the disclosure statement and its projections. Avoid stock of companies *in* bankruptcy.
- *Restructurings:* asset sale or closure big relative to the company, with aligned management and a catalyst.
- *Recaps and stubs; LEAPS and warrants:* leverage on a researched idea with loss capped at the premium. Keep LEAPS to 10-15% of the portfolio.
- *Risk arbitrage:* no, for individuals (make $1-2, lose $10+).
- *Rights offerings used as spinoffs:* "stop and look", especially with oversubscription privileges and insiders exercising.

---

## 4. Verify: the forensic check (Schilit, Financial Shenanigans)

Run this **before** valuing any stock. The question is never just "is the accounting wrong?" but **"what business problem is this accounting hiding?"** Look at at least 8-12 quarters and 3-5 years, and ask "why?" and "why now?" about every change.

**Environment flags (proxy, 8-Ks, auditor's report):** win-at-all-costs culture; boasted streaks of beating estimates; dominant CEO with no checks; weak or captured board and audit committee; pay tied to stock price alone or to non-GAAP metrics; very long auditor tenure; listing via reverse merger or SPAC; executives with past enforcement actions; bought from private equity after an LBO.

**Walk-away signals (until restated numbers are out):** revenue-recognition investigation, non-reliance on prior statements, public fight with the auditor, auditor resignation or withdrawn opinion, late filing (NT 10-K), sudden CFO exit, material weakness. First estimates of restatements are almost always far too small.

**Proxy check (Staley): who is it run for?** Top cash pay large next to net income; relatives as officers or suppliers; much of sales via insiders' firms; loans to officers; cash SARs, tax gross-ups, rich severance; insiders selling in the company's own offering or hedging shares by swap (a sale); managers' record at past companies (mistakes repeat). Needing three reads to follow a proxy is itself a finding.

**The 15-number quick screen:**

| # | Metric | Red flag |
|---|---|---|
| 1 | Operating cash flow (CFFO) vs net income, also 3-yr cumulative | Income growing, CFFO flat or falling; CFFO persistently below income |
| 2 | Free cash flow = CFFO − capex | FCF falling while earnings look fine (capitalised expenses) |
| 3 | FCF after acquisitions = CFFO − capex − cash paid for acquisitions | Negative year after year at a serial acquirer |
| 4 | DSO = *ending* receivables ÷ revenue × days | Rising faster than history, or sudden fall right after a rise |
| 5 | Receivables growth vs revenue growth | Receivables outgrow sales; new long-term, unbilled or notes receivable |
| 6 | Bad-debt allowance ÷ gross receivables | Falling while receivables rise |
| 7 | DSI = inventory ÷ COGS × days; inventory vs COGS growth (YoY) | Inventory growth well above COGS growth: Staley's most reliable stumble sign; finished-goods share rising (not for tech) |
| 8 | DPO = payables ÷ COGS × days | A jump driving CFFO growth (unsustainable) |
| 9 | Soft assets (prepaids, other assets, deferred costs, capitalised software) | New account or fast growth |
| 10 | Reserves and accruals (warranty, restructuring, deferred revenue) | Sharp releases (earnings boost) or a cookie-jar build-up |
| 11 | Expense-accrual ratios (bad debt, obsolescence, warranty, returns ÷ revenue) | Several falling at once: "head for the hills" |
| 12 | Gross margin and SG&A ratio vs revenue growth | Operating income growing far faster than revenue |
| 13 | Depreciation ÷ gross PP&E; capitalised software ÷ R&D | Useful lives lengthening; capitalisation share rising |
| 14 | Capex vs guidance and industry | Capex jumps while the industry slumps |
| 15 | Non-GAAP vs GAAP gap | Persistent or widening; the same "one-time" items every year |

**Cash flow swing test:** if CFFO growth comes mostly from one or two working-capital swings (receivables, payables, inventory, taxes) rather than from income, treat that part as non-recurring. Subtract any increase in sold receivables (factoring) from CFFO.

**Where to read:** earnings release and call (which metrics are headlined, did definitions change); MD&A "Liquidity and Capital Resources"; revenue-recognition footnote (compare wording year over year); accounting changes in estimates (useful lives, reserves, pensions); receivables, inventory, reserves and acquisitions footnotes; related-party transactions; commitments and contingencies; supplemental cash flow info; risk factors (new sentences are fire alarms). Compare each section with the prior period; anything new is a big deal.

**Normalising rules:** treat recurring "one-time" charges, restructuring every year, stock-based compensation and acquisition costs at a serial acquirer as real costs. Restore reserves to prior ratios. Restate under old accounting policies. Any growth from an accounting change will not recur. Use FCF after acquisitions for acquirers. **Non-operating share (Staley):** asset sales, "other income", interest, tax credits and gains hidden in expense lines as a share of pretax; large and repeating (Morrison Knudsen ~70%) means little real earning power.

**Value-trap patterns:** cheap after a "small" restatement; cheap on EBITDA or "cash earnings" while GAAP shows losses and debt grows; cheap roll-ups with negative FCF after acquisitions; earnings propped by reserve releases, pension income or useful-life changes; high dividend funded by borrowing; growth above sustainable growth (ROE × share of profit kept) with a stock, convertible or debt deal every year: lenders decide its fate, and illiquid "cheap" assets don't help when funding stops (Staley). Obscure small caps (the diamond-hunting ground) need the governance screen most: insist on arm's-length revenue, collected cash and a credible auditor. Legal-but-aggressive items (factoring, stretched payables) call for adjustment, not automatic rejection; walk away for substance problems.

---

## 5. Value: conservative intrinsic value as a range

**Principles (Graham, Klarman, Greenwald):** value is a range, not a point. Use several methods; when they disagree, lean toward the lower value. Value from the record and the balance sheet (protection), not from forecasts (prediction). Never take one year's earnings seriously: use 7-10-year averages or mid-cycle numbers. EBITDA is a trap (depreciation is a real cost). DCF is right in theory but fragile: small changes in discount or growth rates swing the terminal value enormously; if small input changes swing value a lot, distrust the method.

**Greenwald's three slices, ordered by reliability:**
1. **Asset value.** Viable industry: reproduction cost (what a new entrant would spend). Dying industry: liquidation value. Rough liquidation haircuts: cash 100%, receivables 85%, inventory 50%, PP&E 45%, goodwill 0. Reproduction adjustments: add back bad-debt allowance and LIFO reserve, mark land to market, cut obsolete inventory, add hidden intangibles (capitalised R&D on a 5-year straight line; 1-3 years of SG&A for customer relationships and distribution). Subtract payables and accruals, then debt (market value) and other real obligations.
2. **Earnings power value (EPV)** = sustainable after-tax operating earnings ÷ cost of capital, assuming **zero growth**. EPV of equity = EPV − debt + excess cash (cash above ~1% of sales) + non-operating assets. Build from EBIT: average recurring "one-time" charges over 5 years and deduct; use mid-cycle margins; add back the growth share of R&D and SG&A (Greenwald used 25% each for Intel); tax at a full normal rate; replace D&A with **maintenance capex** (maintenance capex = total capex − growth capex, where growth capex = average PP&E/sales over 5 years × this year's sales increase). Cost of capital: long Treasury + 1-2 points for stable businesses, higher for cyclical or tech (Greenwald used 8% for WD-40, 12% for Intel). Show EPV at several rates.
3. **Growth value** exists only inside a franchise (see below). Demand that growth come free or serve as the margin of safety.

**Diagnosis: compare asset value with EPV.**
- EPV < asset value: poor management or overcapacity. Value at EPV; upside needs a catalyst (takeover, activist, capacity exit). Growth investment destroys value here.
- EPV ≈ asset value: no competitive advantage. The two confirm each other. Pay nothing for growth.
- EPV > asset value: a franchise. The gap must be explained by a specific, durable barrier to entry, or it will be competed away.

**Real franchises** are rare: government licence or patent; customer captivity (habit, search costs, switching costs); proprietary cost advantage; and the most durable, economies of scale plus some captivity within a local or niche market. A brand alone is not a moat. Evidence: returns on capital above cost of capital for many years, stable market share, failed entrants. Default assumption for most firms: no franchise.

**Growth only adds value when return on capital (ROC) exceeds cost of capital (R).** Value multiple over EPV, M = [1 − (R/ROC)(G/R)] ÷ [1 − G/R]:

| G/R ↓ · ROC/R → | 1.0 | 1.5 | 2.0 | 3.0 |
|---|---|---|---|---|
| 0.25 | 1.00 | 1.11 | 1.17 | 1.22 |
| 0.50 | 1.00 | 1.33 | 1.50 | 1.67 |
| 0.75 | 1.00 | 2.00 | 2.50 | 3.00 |

**Price of "endless" growth (Bernstein: the Nifty-Fifty).** December 1972: Polaroid 96× earnings, McDonald's 80×, IFF 73× vs the S&P 500 at 19×. By 1976 IFF was down 40% while U.S. Steel had more than doubled; the group didn't regain its 1972 peak until July 1980 and, equal-weighted, lagged the S&P 500 from 1976 to 1990. Over 21 years 5 of the 50 lost money, 20 earned less than Treasury bills, only 11 beat the S&P 500. (Bought at the peak, the equal-weight group's total return to end-1993 was still "less than one percentage point below" the S&P's; bought in December 1970 it beat it "by a percentage point per year": good companies, a price that took about two decades to earn back.)

If ROC = R, growth is worth nothing at any speed. Growth multiples are smaller than most people think: a P/E three times the no-growth P/E needs ROC at 3 × R and growth at 75% of R for a long time.

**Other tools:**
- Graham growth formula: value = normal EPS × (8.5 + 2g), g = 7-10-yr expected growth %. Use it backwards to find the growth a price implies, and ask whether that is plausible.
- Lynch PEG and net cash adjustment ($20m cap, $15m net cash, $1m earnings → real P/E ≈ 5).
- Klarman: going-concern (conservative cash flow, scenarios), liquidation or breakup, and comparables only as a cross-check. Cash flow = after-tax earnings + D&A − capex.
- Cap rate: after-tax EBIT ÷ (equity value + debt − cash). Private-market value from recent deal prices per unit or EV/EBITDA.
- Sum of the parts for conglomerates and companies with listed stakes. **Takeover talk (Staley):** the most a buyer would pay (recent comparable deals, minus debt) must beat the price; break-up values that rise with the price are a warning; selling the best division to pay debt is desperation if interest saved < cash flow lost.
- **Cheap banks and insurers are blind pools (Staley).** Adjust book first: strip goodwill, haircut real estate and construction loans, mark odd securities. Compare loan-loss reserves ÷ bad loans with peers (Valley National ~45% vs ~80% before big losses), risky loans ÷ equity, insurers' problem assets ÷ surplus. Equity is often 5-10% of assets; check the local property cycle.
- Historical range: buy when P/E is in the low part of the stock's own range or dividend yield in the high part.
- **Cyclicals (Neff):** value on normal (mid-cycle) earnings; "never capitalize peak earnings" (the P/E shrinks before the peak). Buy at a rock-bottom P/E ~6-9 months before earnings turn; sell into rising demand.
- Leverage shrinks the margin of safety: with $100 of assets and $80 of debt, a 10% asset error halves the equity.
- **Mark forecasts down (Dreman).** Consensus quarterly estimates missed by 44% on average (1973-96), only ~1 in 4 within ±5%, and run too high (S&P growth forecast 21.9%/yr vs 7.8% actual, 1982-97). Cut any forward estimate, avoid methods that need precise forecasts, and expect the worst case to be worse than your first guess.

---

## 6. Decide: margin of safety and the buy case

**Required discount.** Graham: buy at about two-thirds of value or less (margin ~1/3 to 1/2). Michael Price: 40% below value. Klarman: big enough to absorb error, bad luck and a fall in business value, with several independent measures of cheapness at once ("belt and suspenders"). Check the margin every day you hold, not only on purchase.

**Risk is permanent loss of capital, not volatility.** Only a lower price creates excess return; higher risk does not. "Rule No. 1: don't lose money." Compounding makes one big loss ruinous.

**Pre-purchase checklist** (Klarman, Graham/Zweig, Lynch, Schwager combined; "no checklist, no buy"):
1. What is it worth? Low end of a range from at least two methods, on normalised numbers.
2. How big is the discount? Is value mostly tangible or proven earnings?
3. **Why is it cheap?** Name the seller and their reason. If the reason is fundamental, what am I missing? Short interest above ~10% of float: write out the bear case and answer it (Staley: >5% shorted lagged ~5.5%/yr, 1976-90; not squeeze fuel).
4. Did the forensic check (§4) come back clean?
5. What could go wrong? Leverage, refinancing, contingent liabilities, cash burn, customer concentration, binary events.
6. Catalyst: what will make the market see the value, and roughly when? (Valuation sets the distance; a catalyst sets the timing.)
7. Who runs it, and are they aligned? Owner-operators with big personal stakes; open-market insider buying (Form 4 code "P", clusters); buybacks that shrink the share count net of stock comp. Who pays if the strategy fails?
8. Do I understand it? Can I tell the story in two minutes? If not, pass.
9. Is it better than what I own, and better than cash?
10. Would I happily buy more 20-30% lower? If not, don't buy.
11. **Is the old "normal" still normal? (Bernstein)** Regression to the mean "is only a tool; it is not a religion": it can be slow (a new shock interrupts it), it overshoots, and the mean itself can move. Buyers in early 1930, after a ~50% fall, saw prices "fall another 80%" by fall 1932; sellers in early 1955 at the 1929 highs saw prices double both highs nine years later: "normal had shifted to a new location." Write one line on why the stock's old normal (P/E, margins, price) still applies; if the business, industry or balance sheet changed, the mean may have moved.
12. **Thesis-break condition written down:** the observable fact that would prove me wrong.
13. If the market closed for five years, would I still want to own it?
14. Premortem: if this is a disaster in three years, why?

**Dreman's five checks** (start from the cheapest 40%): strong finances; good operating ratios; earnings growth recently at least the market's and **not expected to keep falling** (moderate drops become cliffs); a conservative estimate; an above-average dividend the company can sustain and raise.
- A dividend kept or raised through trouble signals management's confidence (after cuts stocks lagged the market 11% the next year; after increases they beat it 7.5%).
- A cheap stock that looks "too perfect" deserves the forensic check twice; when management's reassurances prove false, sell (Westinghouse).
- Cyclicals: judge on P/CF, P/B or ~5-year average earnings. Loss-makers: small positions, only with certain financial strength.

**"How wrong can I be?" (Neff).** Sales growth must back earnings growth; dollar sales outgrowing units = pricing power; high margins cushion bad news; ROE is the best single yardstick; retained earnings + depreciation should cover working capital and capex; corroborate earnings outside the company. Name the "conduit" that will make the market see the value.

**Courage of your knowledge.** "You are neither right nor wrong because the crowd disagrees with you. You are right because your data and reasoning are right" (Graham). Mr. Market is a servant, not a guide: use his prices, never take them as information about value.

---

## 7. Size, enter, hold, exit, hedge

**Sizing (Schwager, Klarman, Taleb):**
- Size from the downside, not the upside: dollars at risk = position size × (price − realistic value if the thesis is wrong). Keep that near 1-2% of the account, up to 3-5% for top-conviction ideas with a hard asset floor. A real margin of safety allows a larger position for the same dollars at risk.
- Concentration: 10-15 well-understood positions (Klarman, Greenwald); Greenblatt says 6-8 in different industries captures most diversification. Correlated cheap stocks (three regional banks, four oil-service names) are one bet: cap the theme, not just the ticker. A *mechanical* cheap-stock basket needs 20-30 equal-weight names across 15+ industries, twice that for small caps (Dreman).
- Liquidity: cap a position at what you could sell in a few days of normal volume; assume the bid disappears in a crash. Illiquid small caps are exactly where traders got trapped in 1987. Count the spread as a cost ($2.50 bid / $3.50 ask needs +40% to break even); use limit orders (Dreman).
- No leverage on value positions: value can take years, and leverage turns "early" into "wiped out". Never invest money needed in the next 2-3 years.
- Binary events (FDA, litigation, refinancing, rulings): size as if the bad outcome is plausible, or wait.
- Sleep test: if it halved tomorrow, could you act calmly? If not, it is too big.
- **Why size small (Bernstein, Bernoulli 1738).** Losses hurt more than equal gains help, so even a fair bet is a bad one when it is a big share of what you own: "[T]he imprudence of a gambler will be the greater the larger part of his fortune which he exposes to a game of chance." And the real risk is being forced to sell: volatility "tells us nothing about risk until coupled with a consequence"; the risk is not having "the cash he requires to make essential outlays" (Jeffrey). One investor rode out every decline because "I didn't buy in order to sell."
- **Sizing a strategy or bot (Chan, Kelly).** Kelly needs a track record, so use it for a strategy (the paper bot, a mechanical basket), not one stock. Kelly f = m ÷ s², where m is the mean excess return and s² the variance of excess returns. Overestimating m or underestimating s leads to ruin, so **half-Kelly is the most a strategy should ever get, a ceiling not a target**; if it comes out above 1, the answer is still no leverage. Example: 6% excess return with 25% volatility gives Kelly ≈ 0.96, so at most about half the account rides on it. Even half-Kelly can mean a 90%+ drawdown in fat-tailed simulations, so short paper records call for less.
- **Risk budget with an off switch (Chan's CPPI).** Decide up front the most you will lose to a strategy (say half the account). Only that slice trades. When the whole account makes a new high, reset the slice to that fraction of the new total; after losses, don't top it up. If the slice is gone, the strategy stops and gets reviewed. This avoids the usual way strategies end, "the emotional breakdown of the portfolio manager". One strategy per budget; gaps can still overshoot.
- **Option selling needs far less than half-Kelly (Sinclair, Ch. 9).** Lopsided results (many small wins, rare big losses) shrink the right size: "negative skewness decreases the optimal investment fraction" (p. 153); skew-adjusted Kelly f ≈ μ ÷ (μ² + σ²) + λ3·μ² ÷ (μ² + σ²)³, λ3 = skewness (eq. 9.25). A 2% chance of a triple-size loss, easy to miss in the data, halves the right bet. And you never know Kelly exactly: a real short-volatility strategy (1,000 trades, mean $0.059, SD $1.137, skewness −6.199) gave Kelly 0.046 ± 0.031, "an 7% chance" that the true Kelly was below zero, and half-Kelly "still implies a 25% chance" of over-betting (p. 157). Cutting the over-betting chance to 10% needed a Kelly scale factor of 0.0480 (15% → 0.2301, 20% → 0.3748; with no skew 0.2054 / 0.3574 / 0.4782). His fix is the same as Chan's budget: trade only a slice; full Kelly on 43.7% of the account reset at new highs beat quarter Kelly on the whole account (average $117.13 vs $101.70, max drawdown 30% vs 26%; Table 9.4). For Chris: the wheel bot and any put-selling plan get a small fraction of Kelly (about 1/20 for 90% confidence on a short record), inside a fixed risk budget.

**Entry: the three-part test.**
1. Cheap: value well above price (sets the distance).
2. Catalyst or change agent visible (sets the timing).
3. The selling has exhausted itself: bad news no longer makes new lows, the stock holds or rises on a weak quarter, volume dries up on declines. This is the answer to the classic value trap of a cheap stock that keeps getting cheaper.

**Don't buy the day after bad news (Chan).** Drops caused by real news, such as a bad earnings report, tend to keep drifting the same way (post-earnings drift, known since 1968 and still present, though now shorter), while small dips with no news in a stock whose longer trend is fine tend to bounce. Treat a big news drop as a reason to re-check the value, then buy later and calmer if the value held up.

**Earnings surprises (Dreman, 1973-96).** Cheapest 20% by P/E: a good surprise brings a big, lasting gain (+8% vs market in a year, +35% over 5 years); a bad one barely matters. Most expensive 20%: a good surprise fades; a bad one brings a big, lasting loss (about −45% over 5 years).
- **Event trigger** (good news on a hated stock, or bad news on a favorite; can be an FDA ruling, lawsuit or product, not only earnings) changes perception for a long time: treat it as a catalyst. Surprises come in runs because analysts revise slowly.
- So Chan's drift is worst for favorites; bad news on an already-cheap holding is usually minor (re-check the thesis). When bad news knocks down a *good* company you want, **let the dust clear about a quarter**: it is usually cheaper within ~90 days.

**Not acting has value; beware the Winner's Curse (Bernstein).** "Once we act, we forfeit the option of waiting until new information comes along... The more uncertain the outcome, the greater may be the value of procrastination." The Winner's Curse, "overpaying out of a determination to win", hits "an investor in a hurry to buy a stock on which someone has provided a hot tip". Set your top price (buy-below) before looking at the order screen, use a limit order, and let the stock come to you.

Scale in on a plan decided in advance (for example a third now, a third after the next quarter confirms the thesis, a third on the first higher low). Keep a ranked watchlist with buy prices so you can act in panics and tax-loss season.

**Averaging down vs stop-losses (the knowledge base's working rule).** Klarman calls stop-losses "crazy" for value investors and wants room to average down; Livermore says never average a loss. Reconciled through Taleb's ruin logic:
1. Before buying, set a maximum position size and a portfolio-level drawdown at which overall risk is cut.
2. Add to a fallen holding only if the thesis is intact, the forensic check is clean, the business is robust (no accelerating harm from debt or operating leverage), the price has stabilised, and the add stays inside the size limit.
3. If losses are eating into the portfolio-level threshold, cut risk regardless of how cheap the stock looks.
Price falls are information about value; portfolio losses are information about survival.

**If a stop is used at all (Chan).** Stops fit momentum trades but contradict "buy what fell": Chan never found a mean-reversion strategy that a stop improved. Their only job on a value position is disaster insurance against a permanent change in the stock, so set any stop **wider than the stock's worst past drop** (or the worst drawdown in the back-test), never tight. Stops don't protect against overnight gaps or crashes (a flash-crash stop on Accenture filled at $0.01); size so a gap is survivable.
- **No "repair"; exit when wrong (Sinclair).** "The loss is already in your account. That money is gone. Forget about the original trade and ask yourself, 'Given what I now know, what position do I want?'" (p. 86). Stops cost money: with a 10% expected return and 15% standard deviation, a fixed −15% stop cut the average to 9.6% (median 8.6%) and a 15% trailing stop to 9.4% (median 8.0%) (p. 163). Price stops are a trend-following bet; "We should never exit a position when a trader with the same strategy and no position would want to enter" and "A position should be exited when we are wrong" (p. 166).

**Exit triggers (write them into the thesis on day one):**
1. **Value reached:** price at or near re-estimated intrinsic value. Sell or trim; trim rather than sell if value is compounding (a real franchise).
2. **Thesis broken:** the written break condition happened. Sell regardless of price; don't wait to get back to even.
3. **Forensic red flag:** auditor change, cash flow diverging from earnings, receivables or inventory outgrowing sales/COGS for two quarters, a financing deal every year. Treat as a thesis break; drop it if the next 10-Q fixes it.
4. **Peak signals:** cyclicals: new capacity announced, plants full, inventories building; sell before earnings turn. Growth stories (Staley): biggest customer fully stocked (the pipeline is full), sudden international or unrelated expansion, new owned HQ, insiders selling in an offering, the most bullish analyst joins the company, sales stop rising quarter to quarter.
5. **Better horse:** a new idea with clearly more upside per unit of downside, which has passed the full process.
6. **No longer cheap (Dreman's Rule 21):** sell when P/E, P/CF and P/B are back near the market's, "regardless of how favorable prospects may appear", and buy another cheap stock. Needs no value estimate, so it cross-checks trigger 1. Use several ratios; ignore a P/E inflated by a temporary earnings dip; trim rather than sell a real compounder.
7. **Time stop, two steps:** at ~18 months with no catalyst and nothing improved, re-underwrite or trim; at 30-36 months (3.5 years for a cyclical in a dip), sell if it still hasn't worked. Dreman: cheap stocks keep winning 2-8 years and reratings are "slow, even glacial".
8. **Set the sell point on the day you buy.** Raising targets as the price rises leads to "the round trip". Sell at once if the long-term business really deteriorates (not one poor quarter). Switch rarely.
9. **Neff's two reasons:** fundamentals worse (estimates or 5-yr growth cut) or price near target (EPS × target P/E). "If the best we could say was 'it probably won't go down', it became a sale." Rank holdings by appreciation potential (target ÷ price − 1) and recycle the weakest. Sell into strength; "when you feel like bragging about a stock, it's probably time to sell."
10. **Don't sell just because it went up.** Re-ask "would I buy it here, today, at this size?" If earnings and book grew too, the ratios may still be cheap. Lynch made most of his money in years three and four.
"All investments are for sale at the right price" (Klarman). "It is never wrong to change your mind. It is only wrong to change your mind and do nothing about it."

**Portfolio rules:**
- Circuit breaker: about 10% down from the account high, stop buying, review every thesis, cut the broken ones.
- In a losing streak, halve new position sizes until the process produces wins. Raise sizes only after the process has earned it.
- Hold cash when nothing passes the checklist, up to ~20% (Neff). Cash is a position with zero opportunity-cost risk.
- **Neff:** cyclicals ≤ ~30%; popular growth small; steady high-yield names as "dry powder". In a hated industry buy the "good guys": strongest survivors at little or no premium (1990-91 banks).
- Keep a written journal of every buy and sell with the reason; review losers in quiet periods.
- **Low turnover (Dreman).** 0.5% per trade at 100% turnover costs ~2.5% of capital in 5 years. "Buy and weed": replace only stocks that reached market ratios or hit the time stop.

**Panic playbook (Dreman).** (1) Buy in a panic, don't sell: after 11 postwar crises the Dow was up 25.8% a year after the low and 37.5% two years after. (2) Write down the reasons given for lower prices and check them; most fall apart. (3) **Value lifelines:** compare P/E, P/B and yield before, at and after the crisis (1990 banks: P/E 9.4 → 6.3, yield 4.1% → 8.8%); keep normal levels on the watchlist. (4) Financial strength first (banks: losses reserved, capital well above minimum, dividend kept). (5) Spread across the hated group (≤ 2% per name) and buy in tranches: "what looks dirt cheap can often drop another 20% or 30%."

**Hedging (for a value investor):**
- The main hedges are sizing, cash and buying cheap.
- Don't routinely buy puts on individual value names (skew makes them expensive). If you insure, do it cheaply at the portfolio level, occasionally.
- Covered calls on diamonds in the rough are usually a mistake: they cap the rerating and takeovers you are paying for, and are economically a short put.
  - **What a covered call earns (Sinclair, p. 133-137).** "Synthetically a covered call is the same as a short put." Return = stock return × the call's delta + the volatility premium. Example: $100 stock rising 10% a year, 15% realized volatility, 1-year at-the-money call sold at 20% IV for $7.97 ($2.00 above its value at 15%): about 4.7% + 2.0% = 6.7%, below the stock's 10% but with lower volatility. The premium part peaks just above the current price; farther out, the return is mostly the stock's. "Selling options only makes sense if a volatility premium exists" (p. 136). Index record (BXM, June 1988 to September 2019): 8.5% a year vs 7.7%, volatility 12.6% vs 17.3%, max drawdown 40.1% vs 56.8%. Enter when the variance premium is high (it predicts higher stock returns). Value, low-beta and small-cap stocks tend to have the lowest premium, so a call at intrinsic value on a diamond usually earns little extra.
- Selling cash-secured puts at a price you'd happily pay is the honest version: only on fully researched stocks, in sizes you'd want to own.
- Pair hedges (long cheap stock, short sector ETF or expensive peer) isolate the mispricing.
- LEAPS on a researched cheap stock can replace part of a stock position with capped loss (Greenblatt), but keep them small.
- Never hedge to avoid admitting a broken thesis. If it is broken, sell.

**Using options (Natenberg, *Option Volatility & Pricing*).** Options only help when their price is wrong; if your view is only direction, "stick to the underlying" (p. 36, 127).
- **Where the premium is (Sinclair, *Positional Option Trading*, Ch. 4, 6).** Implied volatility is usually above the volatility that follows: S&P 500 1990-2018, the VIX averaged 4.08 points above the next 30 days' realized (median 4.63), positive 85% of the time, worst −53.34 (p. 42-43). "The highest volatility premium is in short-dated options. Long-dated options have very little volatility premium." "The highest volatility premium is in far-out-of-the-money puts. Out-of-the-money calls have very little volatility premium" (p. 111). Index options carry more than single stocks (p. 50). By industry (Vilkov), short 1-month stock volatility earned +31.25% in utilities but −7.66% (t −2.97) in technology: tech options were on average not overpriced (Table 4.7). Best environment: a middle VIX; mean premium 2.61 points with VIX under 13.02, 5.87 over 24.15 but with far wider swings (Table 4.3). Short out-of-the-money put returns come mostly in the last few days; back months earn almost nothing (Tosi and Ziegler, p. 110). For Chris: cash-secured puts below the price are the paid side; far out-of-the-money covered calls and LEAPS are close to fair (good for the LEAPS buyer); SPY/QQQ puts are where the premium is best documented, while AAPL/MSFT must be checked per stock.
- **A cash-secured put earns far less than the stock when you are right (Sinclair, Ch. 8).** 1-year, $100 stock rising 20% a year, 30% volatility, fair option prices: 100 shares averaged $2,640 (75% profitable, worst −$6,260); a long at-the-money call $1,516 (58%, loss capped at −$1,192); a short at-the-money put $706 (78%, worst −$5,172); a short 100/81 put spread $422 (78%, max loss −$1,089), only $216 once the long put is priced at the real skew (Tables 8.1-8.8). "Choosing a short put instead of a long call is really about preferring a high probability of a smaller profit to a larger average profit and positive skewness" (p. 132). For Chris: the put is an entry tool when puts are rich, not a replacement for owning a diamond you expect to rerate.
- **Let the option price pick the tool.** Compare implied volatility (IV) with the stock's recent realized volatility *and* its long-run normal. Weight historical volatility over several windows, most weight on the window closest to the option's life; for very long-dated options the best forecast is the long-run average; blend in IV at 25-75% weight depending on confidence (p. 279-282). Ask: long-run mean volatility, where recent volatility sits against it, its trend, where IV sits and its trend, the option's length, how stable volatility is (p. 282). Natenberg: wanting a long position with IV above your forecast, sell puts (long exposure plus an edge); IV below, buy calls; agree with IV, use the underlying (p. 334). For Chris (adaptation): IV well above both recent and long-run → cash-secured put at FA's buy-below; IV below both → a small LEAPS call (within the 10-15% LEAPS cap); about fair → buy the stock with a limit order at buy-below. On exit near value, sell a covered call at or above value only if calls are expensive; otherwise just sell. Signals contradict, or no view on the stock or the option price → "a disciplined trader will choose to sit on the sidelines" (p. 284, App. D).
  Caution on cheap stocks (Sinclair): don't assume a value name's puts are rich. The evidence conflicts: Di Pietro-Vainberg and Vilkov found value-stock options more expensive (p. 50), but Sinclair's own S&P 100 test (2000-2012) said be long options on low P/E, low P/CF, high-ROE stocks (combined Sharpe 1.44, p. 66), and he writes that value, low-beta and small-cap stocks "tend to have the lowest variance premia" (p. 136). Check each stock's IV against its own realized and long-run volatility; if puts aren't rich, buy the stock at buy-below (or a small LEAPS).
- **LEAPS are a volatility bet too.** Vega is largest for long-dated options: bought at high IV they lose if IV falls back to normal, even while the stock creeps up (p. 115). Long-dated IV moves less and stays near the long-run mean, so judge LEAPS against that mean (p. 292). With 2-year options small rate changes move values significantly: use the real T-bill rate (p. 388). Long-dated and deep in-the-money options have the widest spreads and may not trade for weeks, leaving you "married to the position": check bid AND ask, skip wide markets or demand a bigger edge (p. 196-197); Chris's LEAPS rule (delta 0.70-0.85) is right in this zone. If the stock sits still, the option loses value even if IV rises (p. 294-295). Know the dollar loss if IV drops 5 points.
  Sinclair (Ch. 7): overpaying volatility kills out-of-the-money calls first. 3-month calls on a $100 stock rising 10% a year, paying 30% IV with 22% realized: the in-the-money 80 call still averaged +$2.16 (54% profitable) but every strike from 100 to 120 lost on average (110 call −$0.65, 18% profitable) (Table 7.3, p. 123); fairly priced, all strikes were positive (Table 7.2). "Even when trading purely directionally, implied volatility is very important" (p. 123). This supports the delta 0.70-0.85 LEAPS rule (applying 3-month results to LEAPS is this knowledge base's adaptation). Screen probabilities are risk-neutral (no expected return): for a 1-year 110 call on a $100 stock with 30% volatility and 10% expected return, 32% shown vs 45% real (p. 118), so a "probability of assignment" on a stock you expect to rise is overstated.
- **Early assignment.** Stock calls are exercised early only for the dividend, the day before ex-dividend, when deep in the money with little time value: an in-the-money covered call with an ex-dividend date before expiry can be called away early, losing the dividend (p. 243-245). Puts are exercised early when interest on the strike exceeds remaining time value, most likely the day after ex-dividend; candidates trade near parity with delta near 100 (p. 245-246). A deep in-the-money cash-secured put assigned early is harmless if the cash is truly set aside. Test: "If I owned this option, would I exercise it now?" (p. 256). Early assignment of deep in-the-money short options can force a cash squeeze and liquidation (p. 255-256).
- **No short at-the-money options in the last few days.** Gamma and theta of at-the-money options explode near expiry (p. 111). Models assume no gaps: a gap from 100 to 105 raised a 9-month straddle's value ~7% but a 1-day straddle's ~495% (p. 396); portfolio insurance failed on 19-20 Oct 1987 because of gaps (p. 397). "It can be very dangerous to sell a large number of at-the-money options close to expiration... New traders, in particular, are advised to avoid such positions" (p. 398). Close or roll near-the-money short options a few days before expiry.
- **Index options are usually overpriced.** Portfolio managers buy puts and sell calls (p. 326-327); OEX IV was almost always above 30-day realized volatility in 1989-92 (p. 329); indexes are more volatile falling, and the skew shows "extreme inflation of downside exercise prices" (p. 400, 414-416). Good for a SPY/QQQ put seller, but a fall hits twice (price down, IV up), so size as if assigned. Buy index insurance only when IV is low.
- **Quick move check.** One standard-deviation move ≈ IV ÷ 16 per day (√256), IV ÷ 7.2 per week (√52) (p. 65-66). Strike distance in weekly moves = (strike − price) ÷ (price × IV ÷ 7.2) (p. 381). Example: $50 stock, IV 32% → weekly move ≈ 4.4% ≈ $2.20, so a $47 put is only ~1.4 weekly moves away. One standard deviation covers ~68% of outcomes, two ~95%, but real returns have fat tails: S&P 500 1989-93 worst day −6.12% vs a 0.795% daily standard deviation (~7.7 standard deviations), kurtosis +4.3 (p. 401-404). Treat this as the minimum risk, not a safe distance.
- **Earnings.** IV rises ahead of possible surprises (earnings, reports, products, takeovers) even when the stock is quiet, and often drops right after because "the uncertainty has been removed" (p. 292-294). Selling just before collects inflated premium but carries gap risk: for a cash-secured put, only if glad to own after a bad report. Buying short-dated options just before means overpaying. For LEAPS, earnings matter little.
  Sinclair adds numbers and timing (Ch. 5): selling the front straddle just before earnings (73 large caps, 2005-2010) won 64% of the time but wins were 0.69 the size of losses, skewness −5.4 (p. 72); the edge is bigger with more analyst disagreement and fewer analysts (p. 73). Options lose most when the market is closed: long US equity option portfolios 1996-2007 returned −0.62% over weekends vs +0.18% a day otherwise, and "returns on equity options are negative whenever the market is closed" (Jones and Shemesh, p. 77-78); index option decay (about −0.7% a day) "all... comes from overnight" (p. 75). "On a Friday, sell the options that expire the next Monday. In general, time any short-volatility strategies to include as many non-trading periods as possible" (p. 78). For Chris: a put sale late Friday or before a holiday collects that decay; after earnings, IV is relatively cheap and post-earnings drift continues (p. 70-71).
- **Margin for error and staying power.** "A one-percentage-point margin for error is no margin for error at all" (p. 79): small margin, small size (p. 187-188). A 10-delta short option wins ~9 times in 10, but the tenth loss can exceed all the premium: "the primary consideration is not always how often a strategy wins or loses, but also how much it wins or loses" (p. 102-103); large negative gamma ruined Volume Investors on COMEX in 1985 (p. 105). "No experienced trader will initiate a strategy where short-term bad luck might terminate his trading career" (p. 179). Never "fix" a losing short position by selling more (20 strangles ballooned to 42 × 27 in his example); reduce instead (p. 193-195). Keep cash to hold every position to expiry (p. 387). Every short put fully cash-secured and sized as if assigned within the normal stock cap.
  Sinclair (Ch. 6): far out-of-the-money short options won 78% vs 57% for at-the-money (fairly priced, 1-year) but their worst loss was −$27,683 vs −$15,321 (Tables 6.1-6.2); "The strangle's win percentage is a very powerful piece of feedback that can trick us into doing trades like this even when they have negative expectation" (p. 92); "If you don't have an edge in volatility, you will lose eventually" (p. 93). If choosing a strike by price rather than by value, sell the one with the biggest dollar premium over its value at the at-the-money IV, never simply the highest IV: SPY 2019, the 260 put at 6.28 vs 2.52 at ATM IV; the far 210 put's worst simulated loss was −$1,463,400 vs −$306,928 (Tables 6.19-6.21, p. 106-107). Chris's strike stays at FA's buy-below. When a short put goes wrong, don't "roll to repair": would you sell that put today at that size? If not, close it (p. 86).
- **Option-ticket checklist:** (1) stock fully researched, FA clean, value and buy-below set, else no option; (2) IV vs recent realized AND long-run normal → put / LEAPS / stock; (3) bid and ask: wide on long-dated or deep in-the-money → more edge or skip; (4) LEAPS: dollar loss if IV −5 points, real T-bill rate; (5) strike distance in weekly moves, fat tails mean more; (6) earnings before expiry: seller only if glad to own after a bad report; (7) ex-dividend before expiry on an in-the-money covered call: expect early call-away; (8) short option near the money with days left: close or roll early; (9) sized as if assigned, cash set aside, never roll into a bigger position; (10) no clear view → do nothing.
  Sinclair additions: (11) which side is paid? puts below the price usually, calls above and long-dated options little; on value and tech names check, don't assume; (12) expecting a big rerating → stock or in-the-money LEAPS, not a put; covered call only if the call is clearly rich; (13) judge any put plan by average and worst 10%, not win rate; strategy size a small fraction of Kelly; (14) timing: Friday or pre-holiday sales collect closed-market decay; earnings before expiry = more premium and more gap risk.

---

## 8. Risk philosophy (Taleb, Klarman, Soros)

- **Survival first.** "In a strategy that entails ruin, benefits never offset risks of ruin." Know your "uncle point" and stay well below it. One person over a hundred days is not a hundred people once (ensemble vs time probability).
- **Fat tails.** Markets live in Extremistan: a few days drive most returns, and the worst case is worse than history shows. Long calm is not safety (the turkey). Don't trust standard deviation, beta, Sharpe ratios or VaR as risk measures.
- **The downside tail is heavier (Bernstein).** S&P 500 1926-95: 33 of 840 months moved more than two standard deviations, and 21 of them were down where chance would give 16 or 17: "At the extremes, the market is more likely to destroy fortunes than to create them." Up in 47 of 70 years; down-year losses averaged −15.2%. Volatility shifts (17.7% end-1984 to end-1990, then 10.6% for four years; 1969-75 standard deviation nearly doubled to 22% after a calm 1946-69). Market timing: in cash on only the 5 best days of about 3,500 trading days from May 26, 1970 to April 29, 1994 "just about doubled" the money vs tripled for buy-and-hold. Stay invested in sound cheap stocks; survive the drops through sizing, not timing.
- **Fragility test.** If each extra unit of stress hurts more than the last (debt, operating leverage, refinancing walls, customer concentration), the business is fragile. Prefer robust businesses: low debt, redundancy (cash), many small customers, long survival (Lindy: a business that has sold the same thing profitably for decades will likely keep doing so).
- **Asymmetry and barbell.** Prefer bets that lose small and win big; avoid "picking up nickels in front of a steamroller" (selling naked tail risk, leverage, averaging down on margin). The barbell: most capital very safe, a small part in open-ended upside.
- **Expectation, not probability.** What matters is how much you make or lose when it happens, not how often you are right. Win rate is the least important statistic.
- **Noise.** Look at data and the portfolio rarely; daily moves are mostly noise. Only big changes deserve attention.
- **Luck vs skill and survivorship.** Judge decisions by the alternative histories, not the outcome. Great track records appear by chance in big populations. Bernstein: American Mutual beat the S&P 500 in only 3 of 13 years, yet there was a 20% chance that was luck, and ~30 years of data would be needed for 95% confidence; hot managers and styles cool ("wait two years" before switching); "winning strategies tend to have a brief half-life"; Graham and Buffett both had long stretches of lagging.
- **Skin in the game.** Weight people who own what they recommend. Ignore forecasts and price targets from people with nothing at stake. Smooth, steady earnings can hide tail risk; ask what they are short.
- **Reflexivity (Soros).** Prices can change fundamentals when a company needs capital, refinancing or stock-funded acquisitions; credit booms are slow and busts sharp. Write a hypothesis, look for its flaw, and expect to correct it. Most of the time markets are near equilibrium and this is noise.

## 9. Psychology and discipline

- Temperament beats IQ. "The investor's chief problem, and even his worst enemy, is likely to be himself" (Graham).
- Cut losers that break the thesis; sit with winners. "It never was my thinking that made the big money for me. It always was my sitting" (Livermore).
- No tips. Do your own work; steal ideas from great investors' holdings but still do the homework.
- Market reaction to news is information: bad news that no longer pushes a stock down is a sign of strength; good news that fails to lift it is a warning.
- Danger follows big wins; overconfidence kills. Losing streaks call for smaller size, not catch-up bets. You can't win if you have to win.
- **Name the trap (Bernstein; Kahneman and Tversky, Thaler).** *Loss aversion:* 80% took a sure $3,000 over an 80% chance of $4,000, but 92% gambled on an 80% chance of losing $4,000 rather than accept a sure $3,000 loss; investors gamble "by clinging to their mistakes in the fond hope that some day the market will vindicate their judgment". *Endowment:* mug owners wouldn't sell below $5.25; buyers wouldn't pay over $2.25. *Regret:* selling at $80 and seeing $90 hurts more than an unchosen loss, so people freeze. Fixes: the written thesis-break condition, "would I buy it here, today, at this size?", divide your cost by ten.
- Never buy right after a big rise or sell right after a big drop (Graham). When a holding falls: what changed besides the price? Divide your cost by ten: would you still hold? If the facts changed, sell; if not, consider buying more within limits.
- The method must fit the person; breaking discipline once makes it easier the next time.
- Be patient: value investing means being lonely, early and sometimes lagging in bull markets. There are no called strikes; wait for the fat pitch.
- **Most quit right before it works (Dreman).** Value lagged for years after 1988 and investors gave up at the bottom, just before it won for years: "virtually every time". Cheap stocks beat the market only ~60/40 per quarter but in 87-94% of 5- and 10-year periods.
- **Contrarian, not stubborn (Neff).** "Eventually you have to be right on fundamentals." When media and consensus agree, watch for a turn. His Citicorp averaging down ($33 → $8) worked only after costs far above plan and a dividend cut: survival and size limits first.
- **Confident voices pull your opinion unnoticed** (one confident person shifted others' estimates up to 80%). Write your own estimate before reading opinions. Manias repeat: easy-wealth image, expert cheerleaders, panic, "this time is different". Overreaction is predictable; its timing is not.

---

## 10. Where the books disagree, and the reconciliation

| Question | Camp A | Camp B | Working rule here |
|---|---|---|---|
| Stop-loss or average down? | Klarman, Lynch: average down, no stops | Livermore, Wizards: cut losses, never average down | §7 working rule: thesis + size limit + portfolio drawdown cap; Chan: any stop on a value position only beyond the worst past drop |
| Buy cheap or buy strength? | Graham, Klarman: buy cheap | O'Neil, Livermore: buy new highs | Select on cheapness; time with "selling exhausted" and stabilising price; check the old "normal" still applies (Bernstein: the mean can move) |
| How diversified? | Graham 10-30, net-nets 30-100; Dreman 20-30 equal-weight | Greenblatt 6-8; Klarman 10-15 | 10-15 researched picks; 20-30 equal-weight for mechanical cheap-stock baskets |
| When to sell a winner? | Dreman: ratios near the market's | Lynch, Klarman: not just because it rose | Value reached or market-level ratios (several ratios); trim a real compounder |
| What growth to pay for? | Graham: little; Greenwald: only above the cost of capital | Lynch fast growers 20-25%; Neff 6-20%, ideal 12-20% at P/E 6-9 | Pay for growth only when (growth + yield) ÷ P/E is ≥ ~2× the market's and ROE is high |
| How long to wait? | Catalyst view: ~18 months | Dreman 2.5-3 yrs; Templeton 6 | Review at 18 months, sell at 30-36 if still not working |
| Bad news? | Chan: drops keep drifting | Dreman: barely hurts cheap stocks, crushes favorites | Re-check value; wait ~a quarter before buying a good company just knocked down |
| Forecast or not? | Graham, Greenwald: value from the record | Soros: dynamic hypotheses about others' beliefs | Value from the record; use reflexivity only for financing-dependent situations |
| Options? | Lynch: avoid; Natenberg: use the stock if your view is only direction | Greenblatt: LEAPS/warrants on researched ideas (LEAPS ≤ 10-15% of the portfolio) | Fully researched names only, never short-dated speculation; IV picks the tool (§7): rich vs recent and long-run → cash-secured put at buy-below, cheap → small LEAPS, fair → stock; contradictory signals → nothing. Sinclair: the paid side is puts below the price and short-dated options; value and tech names often aren't rich; a put earns far less than the stock when right |

## 11. Output templates

**Stock analysis (when Chris names a ticker).** Pull live data first and label it. Then:
1. **Verdict up front:** BUY / WATCH / AVOID, with intrinsic value range, buy-below price (about a third under the conservative value) and current margin of safety.
2. **Category and story** in two minutes (Lynch category, why it is cheap, who is selling). Cheapness vs market and industry; surprise tag (Dreman).
3. **Forensic check:** pass, caution or fail, with the specific flags from §4 and the numbers behind them.
4. **Valuation:** at least two methods (for example EPV and asset value, Graham screens, PEG), normalised inputs shown, low end used.
5. **Balance sheet and fragility:** net cash or debt, maturities, current ratio, interest cover, pension and lease obligations.
6. **Insiders and ownership:** insider buying or selling, proxy check, short interest %, buybacks vs dilution, institutional and analyst coverage.
7. **Catalyst and timing:** what unlocks value and when; is the selling exhausted?
8. **Risks and thesis-break condition.**
9. **Sizing and plan:** dollars at risk vs account, tranches, exit triggers incl. ratio sell point, 18-month review, 30-36-month time stop.
10. **Confidence and gaps:** what was live, what was estimated, what to check next.

**Building tools (scanners, scorers, dashboards, bots).**
- Encode the process order: forensic flags gate the valuation; valuation sets buy-below; sizing comes from downside, not upside.
- Useful fields: verdict, intrinsicValue (low/base), buyBelow, marginOfSafety %, category (Lynch), forensic score with named flags, EPV, asset/NCAV value, Graham defensive and enterprising pass/fail per test, P/E × P/B, PEG, net cash per share, insider buying (90 days), active institutional %, analyst count, catalyst, thesisBreak, exit triggers (value reached, no longer cheap vs market, thesis broken, forensic flag, 18-month review and 30-36-month time stop), max position %, dollars at risk. Dreman: ratios vs S&P 500 (≥ 20% cheaper on one, or yield ≥ 1 pt higher), rank within industry, dividend held/raised/cut, surprise tag (event trigger / reinforcing / warning). Neff: totalReturnRatio vs market's, normal-earnings P/E, appreciation potential.
- Treat recurring "one-time" charges and stock comp as costs. Use ending balances for DSO. Use multi-year averages, not one year.
- **Keep scoring simple (Chan, Kahneman).** Combine factors with equal weights or a plain rank sum (rank on each factor, flip the sign where lower is better, add up). Greenblatt's two-factor magic formula is the model. Finely tuned weights mostly fit past noise; if a weight tweak makes history look better, suspect overfitting.
- **Testing a screen or bot honestly (Chan).** Check the data include delisted and bankrupt companies: without them, "buy the beaten-down" screens look far too good (Chan's 10-cheapest-stocks test showed +388% for 2001; the real result was likely near −100%). Use only information available at the time (filing dates), adjust for splits and dividends, include costs, keep rules few and don't re-tune after seeing results. Compare with buy-and-hold of an index. Paper-trade forward and expect live results about **half as good** as the back-test. Write down why it should work and when it gets switched off. A few months or one good year proves little (Bernstein: ~30 years to be 95% sure of a fund's underperformance); judge the process, and expect edges to decay as others copy them.
 For option-selling plans (Sinclair), report the average and worst 10% of results, never the win rate alone.
- **Option tools (Natenberg).** Show IV next to 20/60-day realized and 1-year (long-run) volatility with a plain "expensive / fair / cheap → sell a put / buy the stock / LEAPS" line; ask for bid and ask, not one price, and warn on wide spreads; for LEAPS show the dollar loss if IV drops 5 points and use the real T-bill rate; warn on covered calls that are in the money with an ex-dividend date before expiry; label model probabilities "assumes no gaps"; show strike distance in weekly moves (IV ÷ 7.2) and flag earnings before expiry and short near-the-money options in their last few days.
 Sinclair: label model probabilities "risk-neutral: assumes no expected return"; note that out-of-the-money calls and long-dated options carry little premium.
- Show the data source and timestamp next to every number, and mark estimated values.
- Never let a tool place real trades or move money without the user's explicit confirmation.

## 12. Which book answers which question (reference files)

| Question | Book (file in `references/`) |
|---|---|
| Are the numbers real? Accounting tricks, forensic checklist | Financial Shenanigans, Schilit (`financial-shenanigans.md`, §4) |
| Graham screens, net-nets, margin of safety, defensive vs enterprising | The Intelligent Investor, 2024 ed. (`the-intelligent-investor.md`, §3) |
| Valuation: asset value, EPV, franchise, growth | Value Investing, Greenwald (`value-investing-greenwald.md`, §3) |
| Risk-averse value philosophy, why things are cheap, selling, catalysts | Margin of Safety, Klarman (`margin-of-safety.md`, §3) |
| Finding overlooked stocks, six categories, two-minute story | One Up On Wall Street, Lynch (`one-up-on-wall-street.md`, §3) |
| Special situations: spinoffs, merger securities, post-bankruptcy, LEAPS | You Can Be a Stock Market Genius, Greenblatt (`you-can-be-a-stock-market-genius.md`, §4) |
| Position risk, entries, exits, hedging, pre-trade checklist | The New Market Wizards, Schwager (`the-new-market-wizards.md`, §3 and §11) |
| Trader discipline, cutting losses, risk per trade | Market Wizards, Schwager (`market-wizards.md`) |
| Speculation, tape, sitting tight, psychology | Reminiscences of a Stock Operator, Lefèvre/Livermore (`reminiscences-of-a-stock-operator.md`) |
| Reflexivity, boom/bust, credit cycles | The Alchemy of Finance, Soros (`the-alchemy-of-finance.md`) |
| Luck vs skill, survivorship, noise | Fooled by Randomness, Taleb (`fooled-by-randomness.md`) |
| Fat tails, prediction limits, barbell | The Black Swan, Taleb (`the-black-swan.md`) |
| Fragility, optionality, via negativa, Lindy | Antifragile, Taleb (`antifragile.md`) |
| Incentives, insiders, ruin, stop-loss vs averaging down rule | Skin in the Game, Taleb (`skin-in-the-game.md`, §9) |
| Aphorisms on noise, robustness, advice-givers | The Bed of Procrustes, Taleb (`bed-of-procrustes.md`) |
| Forced-selling bargains, news drift, stops on value positions, Kelly/half-Kelly, risk budget (CPPI), testing screens and bots, simple scoring | Algorithmic Trading, Chan (`algorithmic-trading-chan.md`, §3 and §9 checklist) |
| Low-ratio evidence, industry-relative cheapness, surprises (event triggers), forecast error, sell when no longer cheap, time stop, panic playbook, small caps and spreads, 41 rules | Contrarian Investment Strategies, Dreman (`contrarian-investment-strategies.md`, §3, §4 screens and §10 checklist) |
| Total return ratio, growth band, yield, cyclicals on normal earnings, two sell reasons, recycling, good guys | John Neff on Investing (`john-neff-on-investing.md`, §3, §4 and §10 checklists) |
| What not to buy and when to sell: inventory vs COGS, sustainable growth, proxy check, short interest, growth peaks, banks as blind pools | The Art of Short Selling, Staley (`the-art-of-short-selling.md`, §3 and §10) |
| Regression to the mean and its failures, overreaction evidence (DeBondt-Thaler, value vs glamour), Nifty-Fifty, bet size vs fortune, downside tails, luck vs skill, loss aversion / endowment / regret, Winner's Curse | Against the Gods, Bernstein (`against-the-gods.md`, §3 and §10 checklist) |
| Options: implied vs realized volatility, which tool (stock / cash-secured put / LEAPS), greeks, LEAPS vega and liquidity, early assignment, gap risk near expiry, index skew, earnings IV | Option Volatility & Pricing, Natenberg (`option-volatility-and-pricing.md`, §3 and §9 option-ticket checklist) |
| Options: where the variance premium is (short-dated, puts, index; little in calls and long-dated), value-stock option prices, what a covered call or a cash-secured put really earns, strike choice and the win-rate trap, overpaying IV and LEAPS strikes, risk-neutral vs real probability, Kelly for skewed option selling, no "repair" and stop costs, weekend/overnight/earnings timing | Positional Option Trading, Sinclair (`positional-option-trading.md`, §3 and §10 checklist) |

Each reference file follows the same layout: context, core ideas on one page, rulebook by theme, chapter notes, case or story index, traps or mistakes, quotes, people, applying it today for Chris, limits and critiques, cross-reference hooks, glossary, source note.

## 13. Limits

- The books are mostly from 1923-2013 (Intelligent Investor commentary updated 2024; Neff's Windsor data 1964-95). Dreman's data end in 1996-97 (Staley's cases 1982-96; Bernstein's data to 1995); Sinclair's option data run to 2018-2019 and are mostly index options, S&P 100 stocks or simulations, with little on small neglected stocks; since then value lagged growth for much of 2007-2020, a longer drought than any he tested [outside the books]. Dollar thresholds, P/E norms and bond yields must be translated to today's rates; compare with the company's own history and peers rather than fixed numbers.
- Accounting has changed: goodwill is impairment-tested not amortised, leases are on the balance sheet (count them as debt-like), revenue follows ASC 606, and non-GAAP metrics are everywhere.
- Mechanical screens decay once widely followed. Net-nets are now rare and often cash-burning.
- Rules marked as adaptations in the reference files (sizing formula, tranche splits, liquidity rule of thumb, cash-secured puts, the retail version of Chan's forced-selling signals, the half-Kelly worked example, the IV-to-tool rule, the two-step time stop, Neff's buckets for a small account, applying Sinclair's 3-month call results to LEAPS, the 1/20-of-Kelly figure for option-selling plans) are this knowledge base's syntheses, not the authors' words.
- This skill cannot see the market. Every live number must come from a data tool, with its source stated.
