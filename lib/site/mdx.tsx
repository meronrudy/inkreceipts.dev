import { compileMDX } from "next-mdx-remote/rsc";
import type { HTMLAttributes, ReactElement } from "react";

const baseComponents = {
  h2: (props: HTMLAttributes<HTMLHeadingElement>) => <h2 className="content-h2" {...props} />,
  h3: (props: HTMLAttributes<HTMLHeadingElement>) => <h3 className="content-h3" {...props} />,
  p: (props: HTMLAttributes<HTMLParagraphElement>) => <p className="content-p" {...props} />,
  ul: (props: HTMLAttributes<HTMLUListElement>) => <ul className="content-list" {...props} />,
  ol: (props: HTMLAttributes<HTMLOListElement>) => <ol className="content-list content-list-ordered" {...props} />,
  blockquote: (props: HTMLAttributes<HTMLQuoteElement>) => <blockquote className="content-quote" {...props} />,
  code: (props: HTMLAttributes<HTMLElement>) => <code className="content-inline-code" {...props} />,
  pre: (props: HTMLAttributes<HTMLPreElement>) => <pre className="content-code-block" {...props} />
};

export async function renderMdx(source: string): Promise<ReactElement> {
  const compiled = await compileMDX({
    source,
    components: baseComponents
  });
  return compiled.content;
}
