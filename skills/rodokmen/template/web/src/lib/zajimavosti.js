// Oddíl s tímto nadpisem (návod: reference/pribehy.md) se na webu ukáže zvlášť pod příběhy rodiny.
export const OKOLI = 'Co se dělo kolem naší rodiny';

export function rozdel(html) {
  const jeOkoli = (oddil) => oddil.match(/^<h2[^>]*>(.*?)<\/h2>/s)?.[1].trim() === OKOLI;
  const oddily = html.split(/(?=<h2[\s>])/);
  return { rodina: oddily.filter((o) => !jeOkoli(o)).join(''), okoli: oddily.filter(jeOkoli).join('') };
}
