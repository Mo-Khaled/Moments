(() => {
  const init = root => {
    if (root.dataset.initialized) return;
    root.dataset.initialized = 'true';
    const $ = s => root.querySelector(s), $$ = s => [...root.querySelectorAll(s)];
    const ar = root.dataset.ar === 'true', tr = (en, a) => ar ? a : en;
    const locale = (root.dataset.root || '/').replace(/\/?$/, '/');
    const min = Number(root.dataset.min), max = Math.max(min, Number(root.dataset.max));
    const enabled = root.dataset.enabled === 'true';
    let step = 0, items = new Map(), box = null, busy = false, giftId = null;
    const note = {to:'', message:'', from:''};
    const money = cents => new Intl.NumberFormat(ar?'ar-EG':'en-EG',{style:'currency',currency:'EGP',maximumFractionDigits:2}).format(cents/100);
    const count = () => [...items.values()].reduce((a,b)=>a+b.quantity,0);
    const total = () => [...items.values()].reduce((a,b)=>a+b.price*b.quantity,0)+(box?box.price:0);
    const validBox = () => box && box.capacity > 0 && count() <= box.capacity;
    const valid = () => count() >= min && count() <= max && validBox();
    const error = msg => {const el=$('[data-error]');el.textContent=msg;el.hidden=!msg;};
    function node(tag,text,cls){const el=document.createElement(tag);el.textContent=text;if(cls)el.className=cls;return el;}
    function line(text,price,action){
      const row=node('div','','m-gb-line');row.append(node('span',text),node('strong',price));
      if(action){const b=node('button',tr('Remove','حذف'));b.type='button';b.disabled=busy;b.addEventListener('click',action);row.append(b);}
      return row;
    }
    const syncV11 = () => {
      const qtyTotal = count();
      $$('[data-gb-variant]').forEach(card => {
        const item = items.get(card.dataset.gbVariant), qty = item?.quantity || 0;
        const add = card.querySelector('[data-product-id]'), controls = card.querySelector('[data-gb-qty]');
        if (add) add.hidden = qty > 0;
        if (controls) controls.hidden = qty === 0;
        const label = card.querySelector('[data-gb-qty-value]');
        if (label) label.textContent = String(qty);
        const increase = card.querySelector('[data-gb-increase]');
        if (increase) increase.disabled = busy || qtyTotal >= max;
        card.classList.toggle('is-selected', qty > 0);
      });
      $$('[data-step]').forEach(btn => {btn.dataset.complete = String(Number(btn.dataset.step) < step);});
      $('[data-gb-sticky-count]').textContent = tr('Your gift (', 'هديتك (') + qtyTotal + ')';
      $('[data-gb-sticky-total]').textContent = money(total());
      const badge = $('[data-gb-fab-count]');
      if(badge){badge.textContent=String(qtyTotal);badge.hidden=qtyTotal===0;}
      const mini = $('[data-gb-sticky-items]');
      mini.replaceChildren();
      if (!qtyTotal) mini.append(node('p', tr('No products selected.', 'لسه ما اخترتش منتجات.')));
      for (const item of items.values()) mini.append(line(item.title + ' × ' + item.quantity, money(item.price * item.quantity)));
      $('[data-gb-sticky-back]').disabled = busy || step === 0;
      const continueButton = $('[data-gb-sticky-next]');
      continueButton.hidden = step === 3;
      continueButton.disabled = busy;
      continueButton.textContent = step === 0 ? tr('Continue to Box →','التالي: البوكس ←') : step === 1 ? tr('Continue to Card →','التالي: الكارت ←') : tr('Continue to Review →','التالي: المراجعة ←');
    };
    function render(){
      $$('[data-panel]').forEach(p=>p.hidden=Number(p.dataset.panel)!==step);
      $$('[data-step]').forEach(b=>{const s=Number(b.dataset.step);if(s===step)b.setAttribute('aria-current','step');else b.removeAttribute('aria-current');b.disabled=busy;});
      $('[data-prev]').disabled=step===0||busy;
      $('[data-next]').hidden=step===3;$('[data-next]').disabled=busy;
      const list=$('[data-selected]');list.replaceChildren();
      if(!count())list.append(node('p',tr('No products selected yet.','لسه ما اخترتش منتجات.')));
      for (const [id,item] of items) {
        const row = line(item.title + ' × ' + item.quantity, money(item.price * item.quantity), () => { if(item.quantity>1)item.quantity--;else items.delete(id);giftId=null;render(); });
        const plus = node('button', '+'); plus.type = 'button'; plus.disabled = busy || count() >= max;
        plus.setAttribute('aria-label', tr('Increase quantity of ', 'زيادة كمية ') + item.title);
        plus.addEventListener('click', () => { if(count()>=max)return;item.quantity++;giftId=null;render(); });
        const minus = row.querySelector('button'); if(minus){minus.textContent = '−'; minus.setAttribute('aria-label', tr('Decrease quantity of ', 'تقليل كمية ') + item.title);}
        row.append(plus);list.append(row);
      }
      $('[data-box-summary]').textContent=box?box.title+' · '+money(box.price):tr('No box selected','لم يتم اختيار بوكس');
      $('[data-total]').textContent=money(total());
      $$('[data-box-id]').forEach(b=>{b.setAttribute('aria-pressed',String(box?.id===b.dataset.boxId));b.disabled=busy;});
      $$('[data-product-id]').forEach(b=>b.disabled=busy||count()>=max);
      syncV11();
      const review=$('[data-review]');review.replaceChildren();
      for(const item of items.values())review.append(line(item.title+' × '+item.quantity,money(item.price*item.quantity)));
      if(box)review.append(line(box.title,money(box.price)));
      for(const [key,label] of [['to',tr('To','إلى')],['message',tr('Message','الرسالة')],['from',tr('From','من')]])if(note[key])review.append(node('p',label+': '+note[key]));
      review.append(line(tr('Subtotal','الإجمالي'),money(total())));
      $('[data-checkout-notice]').textContent=!enabled?tr('Preview only. Ordering will be enabled once gift packaging is ready.','معاينة فقط. هنفعّل الطلب بعد تجهيز التغليف.'):!valid()?tr('Choose enough products and a box with sufficient confirmed capacity.','اختار المنتجات وبوكس بسعة مؤكدة ومناسبة.'):tr('Your selected products and personal note will be grouped together.','منتجاتك ورسالتك هيتجمعوا في هدية واحدة.');
      $('[data-add-cart]').disabled=busy||!enabled||!valid();
      for(const key of Object.keys(note))$('[data-preview="'+key+'"]').textContent=note[key]||({to:tr('To someone special','إلى شخص مميز'),message:tr('Your words go here.','كلماتك هنا.'),from:''}[key]);
    }
    const fab = $('[data-gb-fab]'), panel = $('[data-gb-fab-panel]');
    const closeFab = () => {panel.hidden = true; fab.setAttribute('aria-expanded', 'false');};
    const setFab = open => {panel.hidden = !open; fab.setAttribute('aria-expanded', String(open));};
    fab.addEventListener('click', () => setFab(panel.hidden));
    document.addEventListener('pointerdown', e => {
      if (!panel.hidden && !root.querySelector('[data-gb-sticky]').contains(e.target)) closeFab();
    });
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && !panel.hidden) {closeFab(); fab.focus();}
    });
    function go(s){
      if (busy) return;
      step = Math.max(0, Math.min(3, s));
      error('');
      render();
      closeFab();
      root.querySelector('.m-gb-steps')?.scrollIntoView({behavior: 'smooth', block: 'start'});
    }
    $$('[data-step]').forEach(b=>b.addEventListener('click',()=>go(Number(b.dataset.step))));
    $('[data-prev]').addEventListener('click',()=>go(step-1));
    $('[data-next]').addEventListener('click',()=>{if(step===0&&count()<min){error(tr('Choose at least '+min+' product(s).','اختار عدد المنتجات المطلوب أولًا.'));return;}if(step===1&&enabled&&!validBox()){error(tr('Choose a box with enough confirmed capacity.','اختار بوكس بسعة مناسبة.'));return;}go(step+1);});
    $$('[data-product-id]').forEach(b=>b.addEventListener('click',()=>{if(busy||count()>=max)return;const id=b.dataset.productId;if(items.has(id))items.get(id).quantity++;else items.set(id,{id,title:b.dataset.title,price:Number(b.dataset.price),quantity:1});giftId=null;error('');render();}));
    $$('[data-box-id]').forEach(b=>b.addEventListener('click',()=>{box={id:b.dataset.boxId,title:b.dataset.title,price:Number(b.dataset.price),capacity:Number(b.dataset.capacity)};giftId=null;error(box.capacity<=0?tr('Box capacity is not configured.','سعة البوكس لم تتحدد بعد.'):count()>box.capacity?tr('Too many products for this box.','عدد المنتجات أكبر من سعة البوكس.'):'');render();}));
    $$('[data-note]').forEach(input=>input.addEventListener('input',()=>{note[input.dataset.note]=input.value;giftId=null;render();}));
    const search = $('[data-search]');
    let selectedCategory = 'all';
    const cards = $$('[data-product-search]');
    $$('[data-category-filter]').forEach(btn => {
      if (btn.dataset.categoryFilter !== 'all' && !cards.some(card => card.dataset.category === btn.dataset.categoryFilter)) btn.hidden = true;
    });
    const filterCards = () => {
      const q = (search?.value || '').trim().toLocaleLowerCase();
      let shown = 0;
      cards.forEach(card => {
        const visible = (selectedCategory === 'all' || card.dataset.category === selectedCategory) && card.dataset.productSearch.toLocaleLowerCase().includes(q);
        card.hidden = !visible;
        if (visible) shown++;
      });
      const empty = $('[data-no-results]');
      if (empty) empty.hidden = shown > 0;
    };
    if (search) search.addEventListener('input', filterCards);
    $$('[data-category-filter]').forEach(btn => btn.addEventListener('click', () => {
      selectedCategory = btn.dataset.categoryFilter;
      $$('[data-category-filter]').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
      filterCards();
    }));
    $$('[data-gb-increase]').forEach(btn => btn.addEventListener('click', () => {
      if (busy || count() >= max) return;
      const target = $$('[data-product-id]').find(b => b.dataset.productId === btn.dataset.gbIncrease);
      if (target) target.click();
    }));
    $$('[data-gb-decrease]').forEach(btn => btn.addEventListener('click', () => {
      if (busy) return;
      const id = btn.dataset.gbDecrease, item = items.get(id);
      if (!item) return;
      if (item.quantity > 1) item.quantity--; else items.delete(id);
      giftId = null; error(''); render();
    }));
    const advanceViaSticky = (selector) => {
      const previousStep = step;
      $(selector).click();
      if(step!==previousStep)closeFab();
    };
    $('[data-gb-sticky-back]').addEventListener('click', () => advanceViaSticky('[data-prev]'));
    $('[data-gb-sticky-next]').addEventListener('click', () => advanceViaSticky('[data-next]'));
    $('[data-add-cart]').addEventListener('click',async()=>{
      if(!enabled||!valid()||busy)return;
      busy=true;error('');render();
      giftId=giftId||('GB-'+(globalThis.crypto?.randomUUID?.()||Date.now()+'-'+Math.random().toString(36).slice(2)));
      const props={'Gift ID':giftId};
      const payload=[...items.values()].map(item=>({id:Number(item.id),quantity:item.quantity,properties:{...props,'Gift role':'Product'}}));
      const packing={...props,'Gift role':'Box'};
      if(note.to.trim())packing['Gift to']=note.to.trim();
      if(note.message.trim())packing['Gift message']=note.message.trim();
      if(note.from.trim())packing['Gift from']=note.from.trim();
      payload.push({id:Number(box.id),quantity:1,properties:packing});
      try{
        // Reconcile an earlier uncertain request before submitting a duplicate gift.
        const cartRes=await fetch(locale+'cart.js',{cache:'no-store'});
        if(!cartRes.ok)throw new Error('cart');
        const cart=await cartRes.json();
        const previous=cart.items.filter(i=>i.properties?.['Gift ID']===giftId);
        if(previous.length){window.location.assign(locale+'cart');return;}
        const res=await fetch(locale+'cart/add.js',{method:'POST',headers:{'Content-Type':'application/json','Accept':'application/json'},body:JSON.stringify({items:payload})});
        if(!res.ok)throw new Error('add');
        window.location.assign(locale+'cart');
      }catch(e){error(tr('Unable to add the gift. Check your bag and product availability before retrying.','تعذر إضافة الهدية. راجع السلة وتوفر المنتجات قبل المحاولة مرة أخرى.'));busy=false;render();}
    });
    render();
  };
  const scan=()=>document.querySelectorAll('[data-gift-builder]').forEach(init);
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',scan,{once:true});else scan();
  document.addEventListener('shopify:section:load',scan);
})();
