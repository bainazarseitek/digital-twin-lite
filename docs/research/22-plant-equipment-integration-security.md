# Plant equipment, integration and OT security

- Round: 4
- Model: `claude-sonnet-5-5`
- Tool calls: WebSearch × 22, WebFetch × 3, ToolSearch × 1
- Duration: 90 s
- Started: 2026-12-02T11:18:48.447Z

## Prompt given to the agent

```text
You are an industrial automation and OT-security engineer who has integrated software into plants in Kazakhstan and the CIS. A hackathon team is building "QazTwin Lite", a lite digital twin for small and mid-size manufacturers (paving tile and concrete products, metal fabrication, flour mills, food and beverage). Its Lite tier works from files; its Pro tier ingests live data. The founder previously built a computer-vision product for the Efes Kazakhstan brewery and the hardest part was integration: connecting to plant equipment and passing plant network and data security requirements. They want integration to be the easiest part of this product.

Research in Russian, English and (where useful) Chinese. Run at least 15 web searches and open the pages; prefer equipment makers' manuals and spec sheets, dealer catalogues in Kazakhstan (satu.kz, flagma.kz, kaspi), integrator blogs, PLC forums (plcforum.uz.ua, asutpp.ru, kipia.info, plctalk.net), IEC 62443 / NIST SP 800-82 summaries, Kazakhstan regulations. Report only what you read; mark the rest "practitioner knowledge".

1. Installed base: which machines small Kazakh plants in these industries actually buy (brands, countries, models): vibropresses and block machines (e.g. Chinese QT-series makers, Russian Rifey/Kondor, Turkish makers), concrete batching plants (HZS, Elkon, Meka), steam-curing, plasma/laser CNC and welding equipment, roller mills (Chinese, Turkish Alapala/Ugur/Molino, Russian), packaging lines. Estimated share of Chinese equipment and any evidence.
2. What is inside them: the PLC and HMI brands and models these machines ship with (Siemens S7-200 SMART/S7-1200, Delta DVP, Mitsubishi FX, Xinje, Inovance, Omron; Weintek, Kinco, MCGS, Delta HMIs), VFDs, and power meters common in Kazakhstan (Mercury, Energomera, Saiman, Chinese DIN-rail meters). For each: the communication ports and protocols available (Modbus RTU/TCP, S7, MC protocol, OPC UA, MQTT), whether register maps are documented, and whether the HMI can export logs to USB/CSV.
3. The cheapest reliable ways to get data out without changing the machine's control program: read-only Modbus gateways (Teltonika, USR IOT, Moxa, Waveshare, Elfin), HMI built-in MQTT/data-logging (Weintek EasyAccess, cMT), clip-on current transformers, pulse counters, photo or camera reading of displays, and typical prices. Which of these need no plant IT involvement.
4. Security and trust: what plant IT/security people object to and the patterns that satisfy them: outbound-only connections, DMZ and the Purdue model, data diodes, read-only access, separate cellular uplink, on-premise edge processing, no video or personal data leaving the site, audit logs, local hosting. Kazakhstan-specific rules (personal data localisation, critically important ICT infrastructure objects, requirements for industrial enterprises) in two or three sentences.
5. Lessons from brewery/FMCG integrations (e.g. Efes, Carlsberg, AB InBev, Heineken plants): what typically blocks a vendor (network segmentation, vendor approval, change control, validation) and how successful vendors got through.
6. Design recommendations for the product, concrete and buildable:
   a. an "integration ladder" from zero-touch to deep, with the data each rung gives;
   b. a library of 8–10 prepared "device profiles" (name the exact device, the protocol, and 4–6 signals with example Modbus register addresses or JSON field names where documented; say when an address is illustrative);
   c. a canonical telemetry JSON schema and how a profile maps a vendor payload onto it;
   d. a one-page security statement the team can put in the README;
   e. what to show in a two-minute demo so a plant IT manager believes it.

Output: at most 1 000 words plus a table for 6b and a Sources list of URLs. Do not write or modify any files.
```

## Report handed back (verbatim)

**Evidence caveat.** I ran 22 searches. Page opens were weak: 3 WebFetch attempts returned a useless page, an HTTP 429 and an unreadable PDF. Almost everything below comes from search-result summaries, not from full manuals. "(src)" means a result stated it. "(PK)" means practitioner knowledge, which I did not verify. All register addresses are ILLUSTRATIVE unless noted, so verify them against the exact manual before shipping a profile.

## 1. Installed base
- **Satu.kz listings (src):**
  - Concrete batching plants (БСУ) HZS-35/60/75/90/120 are listed in stock, at about 19M to 48M KZT. HZS180 with Sicoma equipment is also listed.
  - The listings do not name the PLC.
  - Vibrostols and a ZTM1500 vibropress are listed, with price on request.
  - Roller mills from Murska, Multimilla and Fortisman are listed, roughly 14M KZT for one machine.
  - I found no QT4-15 listing from an Almaty seller. QT4-15 is a Chinese block line (21 MPa, 27 kW, per the maker's catalogue).
- **Alapala (src):** Turkish, exports to 85+ countries, and has a Tashkent office. I found no direct Kazakh-installed-base evidence for Alapala, and no evidence at all for Ugur.
- **Chinese share:** No equipment-specific figure found. The only data point is that machinery, equipment and instruments are 57% of Kazakhstan's imports from China (Forbes.kz). In 2024 China was about 29% of all Kazakh imports, though the source does not give the year (Freedom Broker). My view (PK) is that most small-plant vibropresses, HZS plants, plasma cutters and welders are Chinese. Mills and food lines are more often Turkish or Russian.
- **Not found:** Rifey, Kondor, Elkon, Meka, CNC plasma/laser brands, packaging lines and steam-curing systems.

## 2. What is inside
- **Siemens S7-200 SMART:** Has built-in Ethernet and RS485. Modbus RTU is in the manual; S7 on port 102 (PK).
- **Siemens S7-1200:**
  - The S7 protocol (PUT/GET) needs the "permit access with PUT/GET" setting and non-optimized DBs.
  - OPC UA needs firmware V4.2 or later, is licensed, and runs on port 4840 (src).
  - Modbus TCP via MB_SERVER is PK.
- **Delta DVP:**
  - Modbus is built in.
  - D0 sits at 0x1000 (4096) (src).
  - D4096 and above is discontinuous (starts at H9000), per one guide that contradicts a simple +4096 formula.
- **Xinje XC/XD:** D0–D7999 maps to 0x0000–0x1F3F. X/Y are numbered in octal (Neuron docs). Defaults are 9600/8E1 (a lower-quality blog).
- **Inovance H3U/H5U:** Modbus TCP on port 502. D0–D7999 maps to 0x0000 (Neuron doc, small-PLC family). The H3U D range is 0–8511 per Maple Systems, so the H3U base is unconfirmed.
- **Mitsubishi FX3U:** Needs the FX3U-ENET module. Port 502 may need the -P502 variant (a 2013 forum post, dated). MC protocol is binary only (HMS). The Modbus mapping is configured in the module tool.
- **HMIs:**
  - Weintek cMT: MQTT, built-in logging, and browser log viewing over EasyAccess 2.0, which is a paid license (Weintek and Wachendorff). Maple Systems documents Excel export through EasyWeb.
  - Kinco MT4000/5000: supports USB and SD storage. I found no confirmation of MQTT or CSV.
  - MCGS and Delta DOP-B: not confirmed. I found only that Delta DOP-B has RS-232.
- **VFDs:** Delta MS300/C2000 use 2000H control, 2001H frequency command, 2100H status and 2103H/2104H output frequency and current (forum and manual excerpts). The hex addresses must be converted to decimal.
- **Meters:**
  - Mercury 230/231/234/236/238: Incotex's own protocol, "very similar to Modbus" with CRC. It runs over RS485, and the command-system PDF is public (ftp.owen.ru).
  - Eastron SDM230: float32 pairs, FC04, and the register map changes between hardware revisions.
  - Energomera and Saiman: no data found. Energomera CE301 is PK as a similar RS485 meter.

## 3. Cheapest read-only extraction
| Method | Price | Plant IT needed? |
|---|---|---|
| USR-DR154-E, RS485 to 4G with Modbus and MQTT (src) | about €16–18 (distributor) | No, if it has its own SIM |
| Waveshare RS485-to-Ethernet, Modbus/MQTT (src) | about $53–99 | Yes, needs a LAN port |
| Teltonika RUT145/RUT142 (RS485/RS232, Modbus RTU, MQTT) | RUT240 is £230. I found no RUT145 price. | No, if it has its own SIM |
| Weintek EasyAccess/MQTT | paid license | Usually yes |
| Clip-on CTs and pulse counters | (PK) | No |

The no-IT combination is an RS485 tap plus a cellular box. You must set the poll to read-only function codes (FC03/04) yourself. Camera or photo reading of displays is PK and has weak trust value.

## 4. Security patterns and Kazakhstan rules
- **IT objections (PK):** inbound ports, shared accounts, VPN that stays on permanently, unknown firmware, and video leaving the site.
- **Patterns that satisfy them:**
  - Outbound-only TLS or MQTTS from a device the plant approved.
  - Placement in the DMZ, at Purdue Level 3.5.
  - A read-only function-code allowlist.
  - A separate cellular uplink.
  - Edge processing and audit logs.
  - A data diode where it is required.
- **Supporting references:**
  - NIST SP 800-82r3 covers segmentation, DMZs and unidirectional gateways (secondary summaries only).
  - Each new data flow is a conduit that must be assessed (IEC 62443 summaries).
  - Permanent vendor access is a common attack vector (one article).
- **Kazakhstan:**
  - The law on personal data (No. 94-V) requires databases of personal data to be located in Kazakhstan (zakon.kz commentary). Cross-border transfer needs consent.
  - Critical ICT objects (КВОИКИ) fall under Resolution 529, a monitoring order, and sector rules, including ones for the energy sector (prg.kz, inform.kz). I did not read the actual texts. Most small plants are likely outside them (PK), but check each case.

## 5. Brewery lessons
- Carlsberg is moving from "castle" plants to extracted real-time data, and it chose an OT-specific vendor (TXOne case study).
- Hofbräu's suppliers get graduated remote access through segmentation and firewalls (Siemens case study).
- I found nothing on Efes, nothing on change control, and nothing on validation.
- **Practitioner view (PK):** vendors get blocked by firewall change requests and the vendor-approval cycle. Those that succeed start with a passive, pilot, read-only setup and bring a pre-filled network diagram and data-flow sheet.

## 6a. Integration ladder
1. **Files:** CSV or Excel exports of HMI logs, plus operator entries.
2. **Meters:** clip-on CTs and pulse counters give energy and run-time.
3. **Serial tap:** an RS485 cellular gateway gives meter and VFD signals.
4. **LAN:** Modbus TCP, MC or S7 reads from the PLC through a DMZ edge box.
5. **OPC UA or MQTT:** the vendor's own server, plus an approved Pro tier.

## 6b. Device profiles (all addresses illustrative)
| Device | Protocol | Signals (example addresses) |
|---|---|---|
| Eastron SDM230 | Modbus RTU, FC04 | V 0x0000, I 0x0006, P 0x000C, f 0x0046, kWh 0x0156 (float32) |
| Mercury 230 | Incotex RS485 | P, U, I, kWh per the command PDF |
| Delta MS300/C2000 | Modbus RTU | 2001H freq cmd, 2100H status, 2103H freq out, 2104H current |
| Delta DVP | Modbus RTU/TCP | D0 = 4096; M, D counters |
| Xinje XC/XD | Modbus RTU/TCP | D0 = 0x0000; X/Y octal |
| Inovance H3U/H5U | Modbus TCP 502 | D0 = 0x0000, R0 = 0x3000 |
| S7-1200 | OPC UA 4840 or S7 102 | node IDs or non-optimized DB offsets |
| S7-200 SMART | S7 or Modbus | Vx.x mapped to holding registers |
| Mitsubishi FX3U | MC binary (ENET) | D addresses, counters |
| Weintek cMT | MQTT JSON | topic and tag fields configured by the user |

## 6c. Canonical telemetry
```json
{"site":"", "asset":"", "ts":"ISO8601", "signals":[{"k":"power_kw","v":12.3,"u":"kW","q":"good"}], "src":"profile_id"}
```
A profile is YAML. It lists each source address or JSON path, a data type, a scale factor and byte order, and maps them onto a canonical `k`. Example: `0x000C float32 BE -> power_kw`.

## 6d. README security statement
- Read-only polling with FC03/04 only. No writes and no control.
- Outbound-only TLS. No inbound ports and no remote desktop.
- Plant data stays on the edge. Only aggregated signals leave.
- No video and no personal data.
- Hosting in Kazakhstan on request.
- Every poll is logged, and the log is exportable.
- A bill of materials and a network diagram are provided.

## 6e. Two-minute demo
1. Show a diagram of one cable and one outbound arrow.
2. Plug in the gateway and show the packet capture. It shows zero inbound connections and read-only function codes.
3. Unplug the uplink. The device buffers locally.
4. Show the audit log.
5. Show that the Lite tier works from a file alone.

## Sources
- https://satu.kz/Statsionarnye-bsu.html
- https://satu.kz/Valtsovaya-melnitsa.html
- https://satu.kz/Vibrostoly
- https://alapala.com/en/alapala-delivers-its-9th-project-in-mongolia/
- https://forbes.kz/articles/import-iz-kitaya-v-kazahstan-snizilsya-po-itogam-i-iii-kvartalov-2024-goda-71da52
- https://kapital.kz/economic/62123/pochti-48-vsego-importa-iz-kitaya-zavozitsya-v-almaty.html
- https://support.industry.siemens.com/forum/CN/tc/post/916448
- https://support.industry.siemens.com/cs/attachments/109474300/109474300_S7-1200_OPC_SIMATIC-NET_TIA-Portal_en.pdf
- https://industrialmonitordirect.com/blogs/knowledgebase/s7-1200-pc-communication-putget-and-opc-ua-configuration
- https://plcprogramming.io/guides/delta-plc-modbus-address
- https://docs.emqx.com/en/neuron/latest/configuration/south-devices/modbus-xinje-rtu/modbus-xinje-rtu.html
- https://docs.emqx.com/en/neuron/latest/configuration/south-devices/modbus-hc-tcp/modbus-hc-tcp.html
- https://maplesystems.com/support-center/controller-connection-guides/inovance-h3u-series-ethernet-ebpro/
- https://industrialmonitordirect.com/blogs/knowledgebase/configuring-mitsubishi-fx3u-enet-for-modbus-tcpip
- https://mrplc.com/forums/topic/24596-modbus-tcp-with-fx3u-enet/
- https://www.wolfautomation.com/content/weintek-cmt-series-brochure.pdf
- https://www.wachendorff-prozesstechnik.de/en/product-groups/hmi-iiot-edge-gateways/information-on/feature-tables-hmi-iiot-edge-gateways-wachendorff-prozesstechnik/weintek-features-modern-hmi-server-gateway/
- https://maplesystems.com/faq/data-log-export-via-easyweb/
- https://forum.linuxcnc.org/media/kunena/attachments/25835/DELTAMS300RS485ParametersLinuxCNC.pdf
- https://ftp.owen.ru/CoDeSys3/04_Library/05_3.5.11.5/02_Libraries/02_vendor_protocols/merkuriy-sistema-komand-sogl-1-2021-02-02.pdf
- https://habr.com/en/post/315430
- https://res.cloudinary.com/fastron-electronics/image/upload/v1619064123/Eastron%20Europe/SDM230-MODBUS_Protocol.pdf
- https://help.ubidots.com/en/articles/9860091-connect-eastron-sdm230-to-ubidots-over-modbus-rtu
- https://www.soselectronic.com/en-at/articles/usr-iot/usr-iot-usr-dr154-e-3052
- https://controltech.uk.com/products/rut240
- https://nl.rs-online.com/web/p/routers/0735329
- https://www.newegg.com/p/3C6-00U7-008Z2
- https://secureframe.com/blog/nist-800-82
- https://mniedermaier.github.io/OTsecNotes/302-dmz-design.pdf
- https://www.txone.com/customer-stories/carlsberg-developed-unique-approach-to-ot-security-with-support-from-txone/
- https://assets.new.siemens.com/siemens/assets/api/uuid:ea284888-ebad-40da-8c56-156383a75cab/industrial-communication-reference-article-hofbraeu.pdf
- https://www.zakon.kz/stati/4799760-problemnye-voprosy-lokalizatsii.html
- https://astanahub.com/en/blog/lokalizatsiia-dannykh-v-kazakhstane-chto-nuzhno-znat-it-kompanii
- https://www.inform.kz/ru/trebovaniya-kinformbezopasnosti-toplivno-energeticheskogo-kompleksa-usilivayut-v-kazahstane-0b4b43
- https://prg.kz/m/amp/document/36736778
