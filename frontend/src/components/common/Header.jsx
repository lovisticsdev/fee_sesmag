import React from 'react';

function Header({ onToggleDocuments }) {
  return (
    <header className="bg-white border-bottom">
      <nav className="navbar navbar-expand-lg py-2">
        <div className="container-fluid">
          <span className="navbar-brand d-flex align-items-center">
            <i className="bi bi-file-text-fill text-primary me-2"></i>
            <span className="fw-semibold">Fee SESMag</span>
            <span className="ms-2 text-muted fw-normal">Document Analyzer</span>
          </span>
          
          <button 
            className="btn btn-outline-secondary btn-sm d-flex align-items-center gap-2"
            onClick={onToggleDocuments}
          >
            <i className="bi bi-list fs-5"></i>
            <span>Your Documents</span>
            <i className="bi bi-chevron-right ms-1"></i>
          </button>
        </div>
      </nav>
    </header>
  );
}

export default Header;