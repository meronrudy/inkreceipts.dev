import { listProducts } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";

export default async function DeferredProductsPage() {
  const products = listProducts();

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Deferred Product Charters</p>
          <h1 className="display-title document-title">Out-of-boundary product lines</h1>
        </div>
      </section>
      <section className="stack-md">
        {await Promise.all(
          products.map(async (product) => (
            <article key={product.frontmatter.id} className="panel">
              <div className="panel-inner prose-shell">
                <p className="eyebrow">{product.frontmatter.id}</p>
                <h2 className="section-title">{product.frontmatter.title}</h2>
                <p className="lede">{product.frontmatter.summary}</p>
                <p className="record-card__meta">Authorization trigger: {product.frontmatter.authorization_trigger}</p>
                {await renderMdx(product.body)}
              </div>
            </article>
          ))
        )}
      </section>
    </div>
  );
}
