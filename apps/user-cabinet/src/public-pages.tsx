import React,{useEffect,useId,useLayoutEffect,useRef,useState} from 'react';
export type PageBlock={kind:'hero'|'text'|'cta'|'features'|'faq';title:string;text:string;label:string;url:string;items:{title:string;text:string}[]};
export function ContentBlocks({blocks}:{blocks:PageBlock[]}){
 return <>{blocks.map((b,i)=><section className="form-card" key={i}>{b.title&&<h2>{b.title}</h2>}{b.text&&<p style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{b.text}</p>}{b.kind==='cta'&&<a className="btn primary" href={b.url} rel="noopener noreferrer">{b.label}</a>}{b.kind==='features'&&<ul>{b.items.map((x,j)=><li key={j}><strong>{x.title}</strong><p style={{whiteSpace:'pre-wrap'}}>{x.text}</p></li>)}</ul>}{b.kind==='faq'&&b.items.map((x,j)=><details key={j}><summary>{x.title}</summary><p style={{whiteSpace:'pre-wrap'}}>{x.text}</p></details>)}</section>)}</>;
}
const COPY={
 ru:{shop:'В магазин',all:'Все публикации',loading:'Загрузка…',retry:'Повторить загрузку',revision:'Версия публикации',heading:'Новости и документы',kind:'Тип публикации',every:'Все',news:'Новости',landing:'Лендинги',legal:'Юридические страницы',empty:'Публикаций пока нет',more:'Показать ещё'},
 en:{shop:'Shop',all:'All publications',loading:'Loading…',retry:'Retry',revision:'Published revision',heading:'News and documents',kind:'Publication type',every:'All',news:'News',landing:'Landing pages',legal:'Legal pages',empty:'No publications yet',more:'Load more'},
 uk:{shop:'До магазину',all:'Усі публікації',loading:'Завантаження…',retry:'Повторити завантаження',revision:'Версія публікації',heading:'Новини та документи',kind:'Тип публікації',every:'Усі',news:'Новини',landing:'Лендінги',legal:'Юридичні сторінки',empty:'Публікацій поки немає',more:'Показати ще'},
} as const;
type Requester=(path:string,options?:RequestInit)=>Promise<any>;
type Publication = {slug: string; title: string; summary: string};
type PublicationPage = Publication & {blocks: PageBlock[]; revision: number};
const PAGE_SIZE = 50;

export function PublicPages({request, route, locale}: {request: Requester; route: string; locale: string}) {
  const [rows, setRows] = useState<Publication[]>([]);
  const [page, setPage] = useState<PublicationPage | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(true);
  const [kind, setKind] = useState('');
  const [more, setMore] = useState(false);
  const [reload, setReload] = useState(0);
  const active = useRef<{loadingMore: boolean} | null>(null);
  const retryFrom = useRef<{from: HTMLButtonElement; url: string} | null>(null);
  const titleId = useId();
  const focusAfterLoad = useRef<{from: HTMLButtonElement; id: string; url: string} | null>(null);
  const publicationId = (index: number) => `${titleId}-publication-${index}`;
  const slug = route.startsWith('page/') ? route.slice(5) : '';
  const text = COPY[locale as keyof typeof COPY] || COPY.en;
  const filter = kind ? `&kind=${kind}` : '';
  const firstUrl = slug
    ? `/api/public/pages/${encodeURIComponent(slug)}?locale=${locale}`
    : `/api/public/pages?locale=${locale}${filter}`;

  useLayoutEffect(() => {
    const target = focusAfterLoad.current;
    focusAfterLoad.current = null;
    if (target?.url === firstUrl && (document.activeElement === target.from || document.activeElement === document.body)) {
      document.getElementById(target.id)?.focus();
    }
  }, [page, rows, firstUrl]);

  useEffect(() => {
    const query = {loadingMore: false};
    const retry = retryFrom.current;
    retryFrom.current = null;
    active.current = query;
    setBusy(true);
    if (retry?.url !== firstUrl) setError('');
    setPage(null);
    setRows([]);
    setMore(false);
    request(firstUrl).then(result => {
      if (active.current !== query) return;
      if (retry?.url === firstUrl && document.activeElement === retry.from) {
        focusAfterLoad.current = {from: retry.from, id: titleId, url: firstUrl};
      }
      setError('');
      if (slug) {
        setPage(result);
      } else {
        setRows(result);
        setMore(result.length === PAGE_SIZE);
      }
    }).catch(error => {
      if (active.current === query) setError(error.message);
    }).finally(() => {
      if (active.current === query) setBusy(false);
    });
    return () => { active.current = null; };
  }, [request, firstUrl, slug, reload, titleId]);

  function retry(event: React.MouseEvent<HTMLButtonElement>) {
    if (busy || retryFrom.current) return;
    retryFrom.current = {from: event.currentTarget, url: firstUrl};
    setReload(count => count + 1);
  }

  async function next(event: React.MouseEvent<HTMLButtonElement>) {
    const query = active.current;
    if (!query || query.loadingMore || busy || !more) return;
    const from = event.currentTarget;
    query.loadingMore = true;
    setBusy(true);
    setError('');
    try {
      const result: Publication[] = await request(`/api/public/pages?locale=${locale}&offset=${rows.length}${filter}`);
      if (active.current !== query) return;
      if (document.activeElement === from) {
        focusAfterLoad.current = {from, id: result.length ? publicationId(rows.length) : titleId, url: firstUrl};
      }
      setRows(current => [...current, ...result]);
      setMore(result.length === PAGE_SIZE);
    } catch (error: any) {
      if (active.current === query) setError(error.message);
    } finally {
      if (active.current === query) {
        query.loadingMore = false;
        setBusy(false);
      }
    }
  }

  return <main className="content-wrap">
    <div className="btn-row">
      <a href="#overview">{text.shop}</a>
      {slug && <a href="#pages">{text.all}</a>}
    </div>
    {error && <div className="workspace-alert error" role="alert">
      {error}
      {!rows.length && !page && <button type="button" className="btn-ghost publication-retry"
        aria-disabled={busy || undefined} aria-busy={busy || undefined} onClick={retry}>{text.retry}</button>}
    </div>}
    {busy && <p role="status">{text.loading}</p>}
    {page && <article>
      <h1 id={titleId} tabIndex={-1}>{page.title}</h1>
      <p>{page.summary}</p>
      <ContentBlocks blocks={page.blocks}/>
      <small>{text.revision}: {page.revision}</small>
    </article>}
    {!slug && <>
      <h1 id={titleId} tabIndex={-1}>{text.heading}</h1>
      <label>{text.kind}
        <select aria-label={text.kind} value={kind} onChange={event => setKind(event.target.value)}>
          <option value="">{text.every}</option>
          <option value="news">{text.news}</option>
          <option value="landing">{text.landing}</option>
          <option value="legal">{text.legal}</option>
        </select>
      </label>
      {rows.map((item, index) => <article className="form-card" key={item.slug}>
        <h2><a id={publicationId(index)} href={`#page/${item.slug}`}>{item.title}</a></h2>
        <p>{item.summary}</p>
      </article>)}
      {!busy && !rows.length && !error && <p>{text.empty}</p>}
      {more && <button type="button" className="publication-more" aria-disabled={busy || undefined}
        aria-busy={busy || undefined} onClick={next}>{text.more}</button>}
    </>}
  </main>;
}
