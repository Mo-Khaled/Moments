# Performance jdgm-off-2 (mobile, slow 4G, 4x CPU)

Lighthouse on https://momentseg.com, 2026-11-28. Scores vary a few points run to run.

| page | perf | LCP | TBT | CLS | FCP | transferred | requests | JS | images |
|---|---|---|---|---|---|---|---|---|---|
| /products/9-pm-night-out | 39 | 7.0 s | 1,060 ms | 0.012 | 5.2 s | 4750 KB | 284 | 1384 KB | 506 KB |

Heaviest requests on /products/9-pm-night-out:
- 741 KB Document https://www.paypal.com/smart/buttons?fundingSource=paypal&style.label=pay&style.layout=horizontal&style.color=
- 449 KB XHR https://gc.kis.v2.scr.kaspersky-labs.com/7D8B79A2-8974-4D7B-A76A-F4F29624C06BOw0DSuRjl2EKFl-gUcUbZt4rGQpu7DHFg
- 436 KB Document /products/9-pm-night-out?pb=0
- 372 KB Other /cdn/shopifycloud/checkout-web/assets/c1/6ec9a0fa.D_5mz3Xq.js
- 249 KB Script https://gc.kis.v2.scr.kaspersky-labs.com/FD126C42-EBFA-4E12-B309-BB3FDD723AC1/main.js?attr=lo9E3QaSjCgQXaY6OTg
- 249 KB Script https://gc.kis.v2.scr.kaspersky-labs.com/FD126C42-EBFA-4E12-B309-BB3FDD723AC1/main.js?attr=B0c-GrK-JTWNzS4bRjh
- 216 KB Stylesheet https://gc.kis.v2.scr.kaspersky-labs.com/E3E8934C-235A-4B0E-825A-35A08381A191/abn/main.css?attr=aHR0cHM6Ly93d3
- 216 KB Stylesheet https://gc.kis.v2.scr.kaspersky-labs.com/E3E8934C-235A-4B0E-825A-35A08381A191/abn/main.css?attr=aHR0cHM6Ly9tb2
