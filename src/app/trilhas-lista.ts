/** Lista curta de trilhas, gravada na página pelo build: as telas não precisam baixar o catálogo. */
export interface TrilhaCurta { id: number; nome: string; uf: string; url: string }
const no = document.getElementById('trilhas-lista');
const trilhas: TrilhaCurta[] = no ? JSON.parse(no.textContent ?? '[]') : [];
export default trilhas;
