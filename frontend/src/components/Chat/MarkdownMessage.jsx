import React from 'react';

function renderInline(text) {
  const parts = [];
  const pattern = /(\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let lastIndex = 0;
  let match;
  let index = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }

    const token = match[0];
    if (token.startsWith('**')) {
      parts.push(<strong key={`b-${index++}`}>{token.slice(2, -2)}</strong>);
    } else {
      parts.push(<em key={`i-${index++}`}>{token.slice(1, -1)}</em>);
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }
  return parts;
}

function MarkdownMessage({ text = '' }) {
  const lines = String(text).split('\n');
  const blocks = [];
  let listItems = [];

  const flushList = () => {
    if (listItems.length) {
      blocks.push(
        <ul key={`ul-${blocks.length}`} className="mb-2 ps-4">
          {listItems.map((item, index) => (
            <li key={index}>{renderInline(item)}</li>
          ))}
        </ul>
      );
      listItems = [];
    }
  };

  lines.forEach((line, index) => {
    const bulletMatch = line.match(/^\s*[-*]\s+(.+)$/);
    if (bulletMatch) {
      listItems.push(bulletMatch[1]);
      return;
    }

    flushList();
    if (!line.trim()) {
      blocks.push(<div key={`space-${index}`} className="mb-2" />);
      return;
    }

    blocks.push(
      <p key={`p-${index}`} className="mb-2">
        {renderInline(line)}
      </p>
    );
  });

  flushList();
  return <div className="markdown-content">{blocks}</div>;
}

export default MarkdownMessage;
