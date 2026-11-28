"""The proposed Arabic store-content changes (Step 2, 2026-11-28). Read by scripts/apply-arabic.py, which shows them as a
dry run and writes nothing without --apply and the owner's yes. Returns wording is frozen (docs/arabic-glossary.md):
the Arabic refund policy, the returns page body and the three returns cards are not in this list.

Each row: (resource id, key, proposed Arabic, why). For a long text, "replace" rows change only the named words.
"""

SHIPPING_POLICY_AR = """<h2>سياسة الشحن</h2>
<p><strong>مناطق التوصيل:</strong> مصر.</p>
<p><strong>مدة التوصيل:</strong> من ٢ إلى ٥ أيام عمل بعد تأكيد طلبك.</p>
<p><strong>تكلفة الشحن:</strong> ١١٨ ج.م للطلب.</p>
<p>شحن مجاني للطلبات التي تزيد على ٣٠٠٠ ج.م.</p>
<p><strong>الدفع:</strong> الدفع عند الاستلام متاح.</p>
<p><strong>المتابعة والتواصل:</strong> إذا تأخر طلبك أو كان لديك سؤال عن التوصيل، اتصل بنا على <bdi>moments.tunnel@gmail.com</bdi> أو <bdi dir="ltr">+20 10 42517296</bdi>.</p>
<p>يرجى فحص طلبك عند وصوله. للمنتجات التالفة أو غير الصحيحة، راجع سياسة الاسترجاع واتصل بنا خلال ٢٤ ساعة من استلام طلبك.</p>"""

CONTACT_POLICY_AR = """<h2>اتصل بنا</h2>
<p>البريد الإلكتروني: <bdi>moments.tunnel@gmail.com</bdi></p>
<p>الهاتف: <bdi dir="ltr">+20 10 42517296</bdi></p>
<p>لمشكلات الطلبات أو طلبات الاسترجاع، يرجى الاتصال بنا خلال ٢٤ ساعة من استلام طلبك، مع ذكر رقم الطلب وصور واضحة للمنتج ووصف للمشكلة.</p>
<p>اتصل بنا بخصوص: حالة الطلب، وأسئلة التوصيل، وأسئلة المنتجات.</p>"""

# The shipping page follows the English shipping policy (owner 2026-11-28): LE 118, free over LE 3,000, no same day.
# Its returns paragraph is frozen: kept word for word in both languages.
SHIPPING_PAGE_EN = """<div class="policy-page">
  <h1>Shipping Policy</h1>

  <p>Thank you for shopping with MOMENTS. Here's everything you need to know about how we deliver your order.</p>

  <h2>How We Deliver</h2>
  <ol>
    <li>
<strong>Order Confirmed</strong> — You'll receive a confirmation on WhatsApp shortly after placing your order.</li>
    <li>
<strong>Prepared &amp; Dispatched</strong> — Your order is carefully packed and handed to our courier within 1 business day.</li>
    <li>
<strong>Out for Delivery</strong> — Our courier will contact you before arrival.</li>
  </ol>

  <h2>Delivery Coverage &amp; Times</h2>
  <p>We deliver to <strong>all governorates across Egypt</strong>. Delivery takes <strong>2–5 business days</strong> after your order is confirmed.</p>

  <h2>Delivery Cost</h2>
  <p>Delivery fee: <strong>118 EGP</strong> per order.</p>

  <h2>Free Shipping</h2>
  <p>Free shipping on orders over <strong>3,000 EGP</strong>.</p>

  <h2>Cash on Delivery</h2>
  <p>Cash on delivery is available on eligible orders. Please have the exact amount ready when your order arrives.</p>

  <h2>Returns</h2>
  <p>If your order arrives damaged or isn't what you ordered, tell us within <strong>24 hours</strong> of delivery with clear photos of the outer packaging and the product. Manufacturing defects can be reported within <strong>14 days</strong>. See our <a href="/pages/returns-exchange-policy">Returns &amp; Exchange Policy</a>.</p>

  <h2>Contact Us</h2>
  <p>For any delivery questions, contact us via WhatsApp or through our <a href="/pages/contact">Contact</a> page.</p>
</div>"""

SHIPPING_PAGE_AR = """<div class="policy-page">
  <h1>سياسة الشحن</h1>

  <p>شكرًا لتسوقك من MOMENTS. إليك كل ما تحتاج إلى معرفته عن توصيل طلبك.</p>

  <h2>كيف نوصّل طلبك</h2>
  <ol>
    <li><strong>تأكيد الطلب</strong>: تصلك رسالة تأكيد عبر واتساب بعد وقت قصير من تقديم طلبك.</li>
    <li><strong>التجهيز والشحن</strong>: نغلّف طلبك بعناية ونسلّمه إلى مندوب التوصيل خلال يوم عمل واحد.</li>
    <li><strong>في الطريق إليك</strong>: يتصل بك مندوب التوصيل قبل وصوله.</li>
  </ol>

  <h2>مناطق التوصيل ومدته</h2>
  <p>نوصّل إلى <strong>جميع محافظات مصر</strong>. يستغرق التوصيل <strong>من ٢ إلى ٥ أيام عمل</strong> بعد تأكيد طلبك.</p>

  <h2>تكلفة التوصيل</h2>
  <p>رسوم التوصيل: <strong>١١٨ ج.م</strong> للطلب.</p>

  <h2>شحن مجاني</h2>
  <p>شحن مجاني للطلبات التي تزيد على <strong>٣٠٠٠ ج.م</strong>.</p>

  <h2>الدفع عند الاستلام</h2>
  <p>الدفع عند الاستلام متاح للطلبات المؤهلة. يرجى تجهيز المبلغ المطلوب عند وصول طلبك.</p>

  <h2>المرتجعات</h2>
  <p>لو طلبك وصل تالف أو مش اللي طلبته، بلّغنا خلال 24 ساعة من الاستلام مع صور واضحة للكرتونة من برّه وللمنتج. وعيوب التصنيع تقدر تبلّغ عنها خلال 14 يوم . راجع <a href="/ar/pages/returns-exchange-policy">سياسة الاسترجاع</a>.</p>

  <h2>اتصل بنا</h2>
  <p>لأي سؤال عن التوصيل، اتصل بنا عبر واتساب أو من صفحة <a href="/ar/pages/contact">اتصل بنا</a>.</p>
</div>"""

# English page text that changes first (the Arabic is registered against the new English).
PAGE_EN = {'gid://shopify/Page/142989361343': SHIPPING_PAGE_EN}

ROWS = [
    # policies (Settings, Policies): Arabic translation of the English text
    ('gid://shopify/ShopPolicy/45646020799', 'body', SHIPPING_POLICY_AR, "Shipping policy: today Shopify's generic template, not a translation of the English (2 to 5 days, LE 118, free over LE 3,000)"),
    ('gid://shopify/ShopPolicy/45645234367', 'body', CONTACT_POLICY_AR, 'Contact information: no Arabic; the Arabic page shows English'),
    # pages
    ('gid://shopify/Page/142989361343', 'body_html', SHIPPING_PAGE_AR, 'Shipping page: follows the English policy (LE 118 not 80, free over 3,000 not 2,500, no same day), MSA; returns paragraph frozen'),
    ('gid://shopify/Page/142989328575', 'title', 'سياسة الاسترجاع', 'Returns page title: glossary name (the page body stays frozen)'),
    ('gid://shopify/Page/144852746431', 'title', 'النوتات', 'Notes page title: no Arabic'),
    # menu links
    ('gid://shopify/Link/654711521471', 'title', 'سياسة الاسترجاع', 'Footer link to the refund policy, now "Returns policy" (owner decision 2026-11-28; the other returns link was removed)'),
    ('gid://shopify/Link/654711554239', 'title', 'الشروط والأحكام', 'Footer link "Terms of service": glossary'),
    # filters
    ('gid://shopify/OnlineStoreFilterSetting/77643153599', 'label', 'نوع المنتج', 'Filter label: no Arabic'),
    ('gid://shopify/OnlineStoreFilterSetting/77643350207', 'label', 'طابع العطر', 'Filter label: no Arabic'),
    ('gid://shopify/OnlineStoreFilterSetting/77643382975', 'label', 'قوة العطر', 'Filter label: no Arabic'),
    ('gid://shopify/OnlineStoreFilterSetting/77643481279', 'label', 'وقت الاستخدام', 'Filter label: no Arabic'),
    # collections
    ('gid://shopify/Collection/491066687679', 'body_html', '<p>روائح دافئة وغنية للأشهر الباردة.</p>', 'Winter text: the Arabic was the Office text'),
    ('gid://shopify/Collection/491066720447', 'body_html', '<p>روائح دافئة وغنية للأشهر الباردة.</p>', 'Winter text: the Arabic was the Office text'),
    ('gid://shopify/Collection/491066753215', 'body_html', '<p>روائح دافئة وغنية للأشهر الباردة.</p>', 'Winter text: the Arabic was the Office text'),
    ('gid://shopify/Collection/491066785983', 'body_html', '<p>روائح دافئة وغنية للأشهر الباردة.</p>', 'Winter text: the Arabic was the Office text'),
    ('gid://shopify/Collection/493344391359', 'body_html', '<p>كل زجاجة تُحتسب ضمن عرض الباقة: خصم ١٠٪ عند شراء ٣ زجاجات أو أكثر.</p>', 'Bundle perfumes text: no Arabic'),
    # products: names and types with no Arabic
    ('gid://shopify/Product/15472602415295', 'title', 'أيكون', 'Product title: no Arabic (spelled as the store spells other names)'),
    ('gid://shopify/Product/15472602513599', 'title', 'بانش أنجل داست', 'Product title: no Arabic'),
    ('gid://shopify/Product/15386433192127', 'product_type', 'رذاذ عطري', 'Product type: no Arabic'),
    ('gid://shopify/Product/15386433388735', 'product_type', 'عطر', 'Product type: no Arabic'),
    ('gid://shopify/Product/15386434502847', 'product_type', 'عطر', 'Product type: no Arabic'),
    ('gid://shopify/Product/15386436698303', 'product_type', 'عطر', 'Product type: no Arabic'),
    ('gid://shopify/Product/15386462814399', 'product_type', 'بخور', 'Product type: the Arabic said «عطر» for Incense'),
    ('gid://shopify/Product/15386462945471', 'product_type', 'بخور', 'Product type: the Arabic said «عطر» for Incense'),
    ('gid://shopify/Product/15386463011007', 'product_type', 'بخور', 'Product type: the Arabic said «عطر» for Incense'),
    ('gid://shopify/Product/15444667695295', 'product_type', 'إكستريه دو بارفان', 'Product type: no Arabic'),
    ('gid://shopify/Product/15444670021823', 'product_type', 'طقم عطور', 'Product type: no Arabic'),
    ('gid://shopify/Product/15444670251199', 'product_type', 'طقم عطور', 'Product type: no Arabic'),
    ('gid://shopify/Product/15472602415295', 'product_type', 'أو دو بارفان', 'Product type: no Arabic'),
    ('gid://shopify/Product/15472602513599', 'product_type', 'إكستريه دو بارفان', 'Product type: no Arabic'),
]

# Theme template texts on the live theme (translations of section settings). The resource ids carry the theme id and
# are looked up by key at apply time.
THEME_TEXT = [
    ('.section_RHh3pA.group_dMMDgi__text_dHXCyL.text', 'collection.for-him', 'اختيار الخبير لشتاء دافئ.', 'Was «اختيار خبير شتاء ديب» (machine-literal)'),
    ('moments_page.heading', 'page.moments-core', 'اعثر على لحظتك.', 'Outdated: the English gained a full stop'),
    ('text_B6UPW6.text', 'page', 'أصلي ١٠٠٪ ومغلق. اعثر على العطر الذي يناسب لحظتك.', 'Western digits and «ومغلف» for "sealed": same line on 9 page templates'),
    ('section_zMeyVa.text_xdTG6L.text', 'page.returns-exchange-policy', '<h4>سياسة الاسترجاع</h4>', 'Returns page heading: glossary name'),
]
