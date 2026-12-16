# 分頁校對與鏡頭表

逐字位置見 coordinates.json（PDF 左上原點，1920×1080）。pages.jpg 為逐頁縮圖。多數內嵌圖表只有影像邊界，圖內字不在 PDF 文字層。charts.jpg 前九格是專案原圖的縮圖，末格封面僅供比對。採用 docs/presentation_assets 的修訂高解析 PNG 保留原字型，並隨附同版 SVG 供編輯。原簡報白底橙色，影片以深色外框、琥珀色章節與青綠焦點呈現。每段英文逐字稿及精確框選範圍見 timeline.json。

|頁|場次與秒數|畫面、講稿重點及剪輯依據|
|---|---|---|
|1|M01 8|中央題名、下方署名。重排為左側大標與右側抽象網絡，配合 missing connection 提問。|
|2|M02 3|左上六點大綱，右側道路留白，按原比例展示。|
|3|M02 4|切至左上兩組姓名及學號，和 P2 共用一句旁白。|
|4|M03 14|左側 $48.5M 付款至 OPEX-704，移到中央缺邊。採用修訂圖隱去右側 UBO。|
|5|M04 11|依左上、右上、左下、右下強調 ontology、GraphRAG、評估、Graph ML。互動調查由 Demo 承接。|
|6|M05 25|左欄 4,507 SAR、2,763 entities、$35.68B、254 country nodes，右欄三案 $48.5M、$31M、$27.4M，合計 $106.9M。最後看底部限制，Country 橋接見 P9。|
|7|M06 18|左下 VendorEntity、ShellCompany，中央 Jurisdiction，右欄 registeredIn。風險分類是合成設定。|
|8|M07 22|左框 key 與 sameAs，右框 subclass 與 HighRiskShellEntity ≡ ShellCompany ⊓ ∃registeredIn.HighRiskJurisdiction。13–20 秒插入原始 HermiT、同一性、等價類截圖。Neo4j 執行選定 Cypher 規則。|
|9|M08 14|左側 FinCEN、右側 Chain A 示例，最後放大中央共享 Country。三案仍各自獨立。|
|10|M09 16|從左側提問移至中上向量與中下 Cypher、右側生成模型，再回到底部 PATH_TERMINATED。|
|11|M10 22 + M11 13|下方同五題、左上 85%→100%、右上 strict 3/5→5/5、中央 Q3 2→0、Q5 25%→100%。後段限用實測 Test D，不推論所有多跳問題改善。|
|12|M12 25|左圖 betweenness、右圖 Louvain、底部 Latvia 3/5。保留 190 與 Q=0.7555。結構性線索不能作犯罪推論。|
|13|D01–14 90|只有左上標題，無系統畫面。切換為獨立錄影槽，按 ASSETS.md 補拍。|
|14|M13 15|左側七項來源全部保留，空白右欄加入專案 fig12a QR，結語強調人工覆核。|
