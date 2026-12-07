// Storefront-only aliases; no customer data is stored.
const groups = [
 ['Afnan','افنان','أفنان','afnan perfumes','afnan perfume','afnan perfums','afnaan'],
 ['Khadlaj','خدلج','خدلاج','خدلج للعطور','khadlaj perfumes','khadlag','khadlaaj','khadlaj perfume'],
 ['Lattafa','لطافة','لطافه','latafa','lattafah','lattafa perfumes'],
 ['Armaf','ارماف','أرماف','armaaf','armaf perfumes'],
 ['Rasasi','رصاصي','الرصاصي','رساسي','rasassi','rasasi perfumes'],
 ['Nabeel','نبيل','النبيل','nabil','nabeel perfumes'],
 ['Assaf','عساف','العساف','asaf','assaf perfumes'],
 ['IBRAQ','ابراق','إبراق','ibraaq','ibraq perfumes'],
 ['FAAN','فان','faan perfumes'],
 ['Zimaya','زيمايا','زمايا','zimaya perfumes'],
 ['Almas','الماس','ألماس','almas perfumes'],
 ['Le Falcone','لو فالكون','لو فالكوني','le falcon','le falcone perfumes'],
 ['Maison Alhambra','الحمراء','ميزون الحمراء','maison al ham bra','maison alhambra'],
 ['9 PM','9pm','٩ مساء','٩ بي ام','ناين بي ام','ناين بي إم','nine pm'],
 ['9 AM','9am','ناين اي ام','ناين إيه إم','nine am'],
 ['Island','ايلاند','آيلاند','ايلند'],
 ['Yara','يارا'],['Muse','ميوز'],['Turathi','تراثي'],['Supremacy','سوبريماسي','سوبريمسي'],
 ['Shiyaaka','شياكة','شياكا','shiyaka'],['Karus','كاروس'],['Hersh','هيرش','هرش']
];
const fold = s => s.normalize('NFKC').toLowerCase().replace(/[\u064B-\u065F\u0670\u0640]/g,'').replace(/[أإآ]/g,'ا').replace(/[ى]/g,'ي').replace(/ة/g,'ه').replace(/[٠-٩]/g,d=>String('٠١٢٣٤٥٦٧٨٩'.indexOf(d))).replace(/[۰-۹]/g,d=>String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d))).replace(/\s+/g,' ').trim();
const aliases = groups.flatMap(([canonical,...forms])=>[canonical,...forms].map(form=>[fold(form),canonical])).sort((a,b)=>b[0].length-a[0].length);
export function normalizeSearch(value) {
 const raw=String(value||'').trim();
 let query=fold(raw);
 // Match complete words/phrases, not substrings of other product names.
 for(const [alias,canonical] of aliases){
  const escaped=alias.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
  query=query.replace(new RegExp('(^|\\s)'+escaped+'(?=\\s|$)','gu'),(_,prefix)=>prefix+canonical);
 }
 return query === fold(raw) ? raw : query.trim();
}

