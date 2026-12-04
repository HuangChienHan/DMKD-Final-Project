/**
 * cytoscape-fcose 套件型別宣告
 * 供 TypeScript 嚴格模式編譯時識別 fcose 版面演算法擴充模組
 */
declare module 'cytoscape-fcose' {
  import type cytoscape from 'cytoscape';
  const fcose: cytoscape.Ext;
  export default fcose;
}
