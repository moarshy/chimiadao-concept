---
date: 2025-10-03T14:33:44+08:00
researcher: Claude
git_commit: 78a862d4ee7b8f8d69193c61dbec09bb1ec94261
branch: main
repository: catalyst-usecase-concept
topic: "NextJS Frontend Service Feature Specification"
tags: [feature, requirements, specification, nextjs, react, typescript, frontend, chemistry, cardano, wallet]
status: complete
last_updated: 2025-10-03
last_updated_by: Claude
type: feature
---

# NextJS Frontend Service Feature

## Overview

The NextJS Frontend Service provides the user interface for ChimiaDAO's on-chain verifiable chemistry platform, enabling chemists and researchers to draw molecular structures, submit chemical reactions for validation, and interact with the Cardano blockchain. It integrates chemical drawing tools, real-time validation, and blockchain wallet functionality into an intuitive web application.

## Business Value

### For ChimiaDAO Platform
- **User Experience**: Intuitive chemical drawing interface reduces barriers to adoption in chemistry community
- **Real-time Validation**: Live feedback during molecular drawing improves data quality and user satisfaction
- **Blockchain Integration**: Seamless Cardano wallet integration enables transparent, verifiable chemical data recording
- **Scientific Workflow**: Complete end-to-end workflow from molecular design to blockchain validation

### For Chemistry Researchers
- **Familiar Tools**: Web-based chemical drawing tools similar to professional chemistry software
- **Instant Feedback**: Real-time validation prevents errors and provides immediate scientific feedback
- **Transparent Verification**: Direct access to on-chain proofs and IPFS-stored reaction data
- **Collaboration**: Dashboard for sharing and reviewing validated chemical reactions

### For DeSci Ecosystem
- **Open Access**: Web-based platform accessible to global chemistry community
- **Standardization**: Promotes standardized chemical data formats and validation workflows
- **Reproducibility**: Blockchain-backed chemical data enables reproducible science
- **Innovation**: Lowers barriers for chemical data sharing and verification

## Important Context

Note: All paths provided in this document are relative to `packages/nextjs-frontend`, the frontend package in this monorepo.

### Current Implementation Status
Based on analysis of existing services:
- **mol-adt service (:3002)**:  Implemented - Haskell molecular ADT validation, SMILES parsing, property calculation
- **plutus-validator service (:3001)**:  Implemented - Haskell transaction building, CIP-68 metadata, blockchain validation
- **fastapi-backend (:8000)**:  Implemented - Python orchestration layer with user auth, IPFS integration, service coordination
- **nextjs-frontend (:3000)**: L **TO BE IMPLEMENTED** - This specification

### Architecture Integration
The NextJS frontend integrates with the complete microservices architecture:
- **Primary**: NextJS Frontend (:3000) ” FastAPI Backend (:8000)
- **Indirect**: FastAPI Backend ” mol-adt (:3002) + plutus-validator (:3001)
- **Storage**: FastAPI Backend ” PostgreSQL (:5432) + IPFS (:5001)
- **Blockchain**: plutus-validator (:3001) ” Cardano Testnet

### Technology Stack Requirements
Per CLAUDE.md specifications:
- **Package Manager**: Bun for all Node.js operations and dependency management
- **Framework**: Next.js with React and TypeScript
- **Styling**: TailwindCSS for responsive design
- **Chemical Drawing**: ChemDoodle or Ketcher for molecular structure editing
- **Wallet Integration**: Cardano wallet connectors (Nami, Eternl, etc.)

### Data Model Integration
Integration with backend API data models:
- **Chemical Structures**: SMILES/SELFIES notation from chemical drawing tools
- **Reaction Data**: ORD-compliant reaction schemas from FastAPI backend
- **Validation Results**: Aggregated responses from mol-adt and plutus-validator services
- **User Data**: JWT authentication and user management from FastAPI backend

## User Stories

### Chemist - Chemical Reaction Submission Workflow
1. **Chemist**: **Given** I want to submit a new chemical reaction, **when** I open the reaction submission page, **then** I see a chemical drawing interface with tools for drawing molecular structures, reaction conditions input, and a submit button.

2. **Chemist**: **Given** I am drawing a molecule, **when** I add atoms and bonds in the chemical editor, **then** the system provides real-time validation feedback (green for valid structures, red for invalid bonds, yellow for warnings) with response time <200ms.

3. **Chemist**: **Given** I have drawn complete reactants and products, **when** I click submit reaction, **then** the system validates the reaction through the backend services and displays results including molecular validation status, blockchain transaction details, and IPFS storage confirmation.

4. **Chemist**: **Given** my reaction validation fails, **when** I review the error details, **then** I see specific error messages (valence errors, missing atoms, constraint violations) with visual highlighting of problematic atoms and actionable correction suggestions.

### Researcher - Reaction Discovery and Verification
1. **Researcher**: **Given** I want to explore existing validated reactions, **when** I open the reaction browser, **then** I see a searchable list of reactions with thumbnails, validation status, reaction type filters, and sorting options.

2. **Researcher**: **Given** I select a specific reaction, **when** I view the reaction details, **then** I see complete molecular structures with 3D visualization, reaction conditions, validation history, IPFS links, and blockchain transaction proofs.

3. **Researcher**: **Given** I want to verify a reaction's authenticity, **when** I click on blockchain verification, **then** I see the Cardano transaction hash, validator script details, and direct links to Cardano explorer for independent verification.

### User - Wallet Integration and Authentication
1. **User**: **Given** I visit ChimiaDAO for the first time, **when** I click "Connect Wallet", **then** I see a list of supported Cardano wallets (Nami, Eternl, Flint) and can connect using my preferred wallet.

2. **User**: **Given** I have connected my Cardano wallet, **when** I submit a reaction for blockchain recording, **then** my wallet prompts me to sign the transaction with clear metadata showing the chemical data being recorded.

3. **User**: **Given** I am using the platform, **when** my wallet session expires, **then** the system gracefully handles the disconnection and prompts me to reconnect without losing my work.

### Developer - API Integration and Error Handling
1. **Frontend Developer**: **Given** I need to integrate with the FastAPI backend, **when** I make API calls, **then** I receive properly typed responses with comprehensive error handling and loading states.

## Core Functionality

### Chemical Drawing Interface
- **Molecular Editor**: Integration with ChemDoodle or Ketcher for professional-grade chemical structure drawing
- **Real-time Validation**: Live validation during drawing with visual feedback for bonds, valences, and molecular stability
- **Structure Import/Export**: Support for SMILES, SELFIES, and common chemical file formats (MOL, SDF)
- **Responsive Design**: Touch-friendly interface that works on tablets and desktop devices
- **Undo/Redo**: Complete edit history for molecular structure modifications

### Reaction Submission Workflow
- **Multi-step Form**: Guided workflow for reactants ’ products ’ conditions ’ submission
- **Validation Pipeline**: Real-time integration with mol-adt service for structure validation
- **Progress Indicators**: Clear visual feedback during validation, IPFS storage, and blockchain submission
- **Error Handling**: User-friendly error messages with correction suggestions and retry mechanisms
- **Draft Saving**: Auto-save functionality to prevent data loss during long editing sessions

### Blockchain and Wallet Integration
- **Multi-wallet Support**: Support for major Cardano wallets (Nami, Eternl, Flint, Typhon)
- **Transaction Management**: Clear transaction previews with metadata, fees, and confirmation flows
- **Wallet State Management**: Persistent wallet connection with automatic reconnection
- **Network Handling**: Support for Cardano testnet and mainnet with clear network indicators
- **Error Recovery**: Graceful handling of wallet disconnections and transaction failures

### Data Visualization and Dashboard
- **Reaction Browser**: Searchable, filterable grid of validated reactions with pagination
- **Detail Views**: Comprehensive reaction details with 2D/3D molecular visualization
- **Validation History**: Timeline view of validation steps and results
- **User Dashboard**: Personal reaction history, favorites, and submission statistics
- **Export Functionality**: Export reaction data in multiple formats (JSON, CSV, chemical formats)

### User Experience and Accessibility
- **Responsive Design**: Mobile-first design that works across all device sizes
- **Loading States**: Skeleton screens and loading indicators for all async operations
- **Progressive Enhancement**: Core functionality works without JavaScript for accessibility
- **Keyboard Navigation**: Full keyboard navigation support for chemical drawing tools
- **Screen Reader Support**: ARIA labels and semantic HTML for accessibility compliance

## Requirements

### Functional Requirements
- **Chemical Editor Integration**: Full integration with ChemDoodle or Ketcher chemical drawing library
- **Real-time Validation**: Live molecular validation with <200ms response time during drawing
- **Reaction Submission**: Complete workflow from drawing to blockchain submission with progress tracking
- **Wallet Integration**: Support for multiple Cardano wallets with transaction signing
- **Data Visualization**: 2D and 3D molecular structure rendering with interactive controls
- **User Authentication**: JWT-based authentication integration with FastAPI backend
- **Responsive UI**: Mobile-responsive interface optimized for tablets and desktop chemistry work
- **Search and Discovery**: Advanced search functionality for reactions with chemical structure queries

### Non-Functional Requirements

#### Performance
- **Page Load Time**: <3s initial page load with chemical drawing tools ready for use
- **Real-time Validation**: <200ms response time for live molecular structure validation
- **Bundle Size**: <1MB initial JavaScript bundle with lazy loading for chemical libraries
- **Rendering Performance**: Smooth 60fps interactions during molecular drawing and manipulation
- **Image Loading**: <500ms for molecular structure thumbnail generation and display

#### User Experience
- **Browser Support**: Support for modern browsers (Chrome 90+, Firefox 88+, Safari 14+, Edge 90+)
- **Mobile Experience**: Optimized tablet experience for chemical drawing with touch gestures
- **Accessibility**: WCAG 2.1 AA compliance with screen reader support and keyboard navigation
- **Offline Capability**: Basic offline functionality for viewing previously loaded reactions
- **Error Recovery**: Graceful error handling with clear user feedback and recovery options

#### Security & Data Handling
- **Wallet Security**: Non-custodial wallet integration with secure key management
- **Data Privacy**: No storage of private keys or sensitive wallet data in frontend
- **API Security**: Secure communication with backend using HTTPS and proper CORS configuration
- **Input Validation**: Client-side validation with backend verification for all chemical data
- **Session Management**: Secure JWT token handling with automatic refresh and logout

#### Integration Requirements
- **Backend API**: Seamless integration with FastAPI backend REST endpoints
- **Wallet APIs**: Integration with Cardano wallet browser extensions using CIP-30 standard
- **Chemical Libraries**: Integration with chemical drawing tools and molecular visualization libraries
- **State Management**: Efficient state management for complex chemical data and user interactions

## Design Considerations

### Layout & Visual Design
- **Clean Interface**: Minimalist design focused on chemical drawing tools and data visualization
- **Professional Aesthetics**: Scientific application design language suitable for academic and industry use
- **Chemical Conventions**: Color schemes and visual conventions familiar to chemistry professionals
- **Information Hierarchy**: Clear visual hierarchy for reaction components, validation results, and metadata
- **Responsive Grid**: CSS Grid and Flexbox for responsive layout across device sizes

### Chemical Drawing Integration
- **Tool Selection**: Evaluation of ChemDoodle vs Ketcher based on licensing, features, and integration complexity
- **Customization**: Custom toolbar configuration optimized for common organic chemistry structures
- **Export Integration**: Seamless conversion between drawing tools and SMILES/SELFIES formats
- **Performance**: Optimized rendering for complex molecular structures without UI lag
- **Templates**: Pre-built molecular templates for common chemical building blocks

### State Management Architecture
- **Local State**: React hooks and context for component-level state management
- **Global State**: Zustand or Redux Toolkit for application-wide state (user auth, current reactions)
- **Server State**: React Query or SWR for API data fetching, caching, and synchronization
- **Persistent State**: Local storage for user preferences, drafts, and offline capabilities
- **URL State**: Next.js router integration for shareable reaction URLs and deep linking

### Wallet and Blockchain UX
- **Connection Flow**: Simple, secure wallet connection with clear permission explanations
- **Transaction UX**: Clear transaction previews with estimated fees and confirmation times
- **Network Status**: Visual indicators for Cardano network status and connection health
- **Error Handling**: User-friendly error messages for common blockchain interaction issues
- **Progress Tracking**: Real-time updates on transaction status from submission to confirmation

## Implementation Considerations

### Technical Architecture
- **Next.js Framework**: App Router with TypeScript, TailwindCSS, and server-side rendering
- **Component Library**: Custom components built on Radix UI or similar headless component library
- **Chemical Libraries**: ChemDoodle Web Components or Ketcher for molecular drawing and visualization
- **Wallet Integration**: Cardano wallet integration using CIP-30 standard and @cardano-foundation/cardano-connect-with-wallet
- **State Management**: Zustand for global state, React Query for server state management
- **Styling**: TailwindCSS with custom design tokens for scientific application aesthetics

### Package Management & Dependencies
- **Bun Package Manager**: As specified in CLAUDE.md for all Node.js operations and dependency management
- **Core Dependencies**: Next.js 14+, React 18+, TypeScript 5+, TailwindCSS 3+
- **Chemical Libraries**: ChemDoodle or Ketcher (evaluation needed), RDKit-JS for chemical calculations
- **Wallet Libraries**: @cardano-foundation packages, Lucid Cardano for transaction building
- **UI Components**: Radix UI, Framer Motion for animations, React Hook Form for forms
- **Development Tools**: ESLint, Prettier, Vitest for testing, Storybook for component development

### Docker & Deployment
- **Multi-stage Docker**: Optimized Docker image with Bun for dependency management and production builds
- **Environment Configuration**: Environment-based configuration for API endpoints and blockchain network
- **Static Assets**: Optimized asset handling for chemical drawing tools and molecular structure images
- **CDN Integration**: CDN setup for static chemical structure libraries and image assets

### Integration Patterns
- **API Client**: Typed API client for FastAPI backend with proper error handling and retry logic
- **Real-time Updates**: WebSocket or Server-Sent Events for real-time validation feedback
- **Offline Support**: Service worker for offline viewing of previously loaded chemical data
- **Error Boundaries**: React error boundaries for graceful handling of chemical library errors
- **Performance Monitoring**: Integration with monitoring tools for real user monitoring

## Success Criteria

### Core Functionality
- **Chemical Drawing**: Users can draw complex organic molecules with real-time validation feedback
- **Reaction Submission**: Complete end-to-end workflow from molecular drawing to blockchain recording
- **Wallet Integration**: Seamless Cardano wallet connection and transaction signing experience
- **Data Visualization**: Clear, interactive display of molecular structures and reaction data

### Technical Implementation
- **Performance**: All performance requirements met under normal usage conditions
- **Accessibility**: WCAG 2.1 AA compliance verified through automated and manual testing
- **Cross-browser**: Consistent functionality across all supported browsers and devices
- **API Integration**: Reliable communication with FastAPI backend with proper error handling

### User Experience
- **Usability Testing**: 90%+ task completion rate for core user workflows in usability testing
- **Loading Performance**: All pages load within performance requirements on 3G connections
- **Error Recovery**: Users can successfully recover from common error scenarios without losing work
- **Mobile Experience**: Tablet interface provides productive chemical drawing experience

### Business Impact
- **User Adoption**: Enable >50 chemistry researchers to successfully submit and validate reactions
- **Data Quality**: Real-time validation reduces invalid submissions by >80% compared to batch validation
- **Scientific Workflow**: Complete chemical reaction lifecycle from drawing to blockchain proof in <5 minutes
- **Platform Growth**: Frontend supports ³100k Catalyst proposal milestones and user engagement metrics

## Scope Boundaries

### Definitely In Scope
- **Chemical Drawing Interface**: Full molecular structure drawing with chemical editing tools
- **Real-time Validation**: Live feedback during molecular structure creation and editing
- **Reaction Submission**: Complete workflow for submitting reactions for validation and blockchain recording
- **Wallet Integration**: Cardano wallet connection and transaction signing interface
- **Data Visualization**: Interactive 2D/3D molecular structure display and reaction browsing
- **User Dashboard**: Personal reaction history, submission tracking, and account management
- **Responsive Design**: Mobile-responsive interface optimized for tablet chemistry work

### Definitely Out of Scope
- **Chemical Algorithms**: Molecular validation logic (handled by mol-adt service)
- **Blockchain Logic**: Transaction building and validation (handled by plutus-validator service)
- **Backend Services**: API development and service orchestration (handled by fastapi-backend)
- **Chemical Database**: Chemical property databases and literature integration
- **Desktop Applications**: Native desktop application development
- **Advanced Analytics**: Chemical database analytics and machine learning features
- **3D Molecular Modeling**: Advanced 3D molecular modeling and simulation capabilities

### Future Considerations
- **Advanced Drawing Tools**: Protein structure drawing and biochemistry support
- **Collaborative Features**: Real-time collaborative editing of chemical structures
- **Mobile Apps**: Native mobile applications for field chemistry work
- **Advanced Visualization**: Virtual reality molecular visualization and interaction
- **AI Integration**: AI-powered chemical structure prediction and optimization
- **Enterprise Features**: Multi-tenant support for research organizations
- **Educational Tools**: Interactive chemistry education and tutorial features

## Open Questions & Risks

### Questions Needing Resolution
- **Chemical Library Choice**: ChemDoodle (commercial) vs Ketcher (open source) for molecular drawing - licensing and feature comparison needed
- **Wallet Integration Scope**: Which Cardano wallets to prioritize for initial implementation?
- **Mobile Strategy**: Primary focus on tablet experience vs mobile phone optimization?
- **Offline Capabilities**: What level of offline functionality is required for chemistry field work?
- **Performance vs Features**: Trade-offs between chemical library features and bundle size/performance?

### Identified Risks
- **Chemical Library Dependencies**: Large JavaScript bundles from chemical drawing libraries may impact performance
- **Wallet Integration Complexity**: Cardano wallet ecosystem fragmentation may complicate integration
- **Browser Compatibility**: Chemical drawing tools may have limited browser support, especially on mobile
- **User Experience Learning Curve**: Professional chemical drawing tools may be intimidating for casual users
- **Real-time Performance**: Network latency may impact real-time validation user experience
- **Third-party Service Dependencies**: Chemical drawing libraries may have breaking changes or licensing issues

### Mitigation Strategies
- **Progressive Loading**: Lazy load chemical libraries only when needed to reduce initial bundle size
- **Wallet Abstraction**: Use standardized wallet integration libraries to handle wallet diversity
- **Graceful Degradation**: Provide fallback interfaces for unsupported browsers or devices
- **User Onboarding**: Implement guided tutorials and examples for chemical drawing interface
- **Caching Strategy**: Implement intelligent caching for real-time validation to reduce perceived latency
- **Vendor Risk Management**: Evaluate multiple chemical library options and maintain fallback plans

## Next Steps

### Implementation Phases
1. **Phase 1: Project Setup & Basic UI** - Next.js setup, basic layout, navigation, wallet connection
2. **Phase 2: Chemical Drawing Integration** - Integrate chemical drawing library, basic molecular editing
3. **Phase 3: API Integration** - Connect to FastAPI backend, user authentication, data fetching
4. **Phase 4: Reaction Workflows** - Complete reaction submission workflow with validation
5. **Phase 5: Advanced Features** - Real-time validation, 3D visualization, advanced user features
6. **Phase 6: Polish & Optimization** - Performance optimization, accessibility, error handling

### Immediate Actions Required
- **Technology Evaluation**: Compare ChemDoodle vs Ketcher for chemical drawing requirements
- **Project Setup**: Initialize Next.js project with Bun, TypeScript, and TailwindCSS
- **Design System**: Create component library and design tokens for scientific application aesthetics
- **API Client**: Implement typed API client for FastAPI backend integration
- **Wallet Integration**: Implement Cardano wallet connection using CIP-30 standard
- **Basic Layout**: Create responsive layout with navigation, header, and main content areas

Ready for development team assignment and implementation planning.