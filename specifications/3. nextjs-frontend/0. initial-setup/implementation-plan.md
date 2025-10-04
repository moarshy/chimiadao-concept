---
date: 2025-10-03T14:42:02+08:00
researcher: Claude
git_commit: 78a862d4ee7b8f8d69193c61dbec09bb1ec94261
branch: main
repository: catalyst-usecase-concept
topic: "NextJS Frontend Service Implementation Strategy"
tags: [implementation, strategy, nextjs, react, typescript, frontend, chemistry, cardano, wallet, ketcher]
status: complete
last_updated: 2025-10-03
last_updated_by: Claude
type: implementation_strategy
---

# NextJS Frontend Service Implementation Plan

## Overview

Implementing a complete Next.js frontend for ChimiaDAO's on-chain verifiable chemistry platform from scratch. This frontend will provide chemical drawing interfaces, real-time validation, Cardano wallet integration, and comprehensive data visualization for chemistry researchers submitting molecular structures for blockchain validation.

## Current State Analysis

### Infrastructure Ready for Integration:
- **FastAPI Backend (:8000)**: Complete service orchestration with data models for molecules, reactions, and users
- **mol-adt Service (:3002)**: Haskell molecular validation with SMILES parsing and property calculation
- **plutus-validator Service (:3001)**: Blockchain transaction building and CIP-68 metadata validation
- **PostgreSQL + IPFS**: Database and decentralized storage configured and operational
- **Docker Environment**: Service orchestration configured with frontend port :3000 ready

### Key Infrastructure Discoveries:
- CORS configured for `localhost:3000` in FastAPI backend (`app/main.py:69-76`)
- Docker Compose frontend service configured at `docker-compose.yml:148-164`
- Health check patterns established across all services
- Bun package manager mandated by CLAUDE.md for all frontend operations

### Current Gap:
- **No frontend code exists** - building complete Next.js application from zero
- Backend API routes need implementation (models exist, routes missing)
- Directory structure: Using `packages/frontend/` to match Docker configuration

## What We're NOT Doing

- **Chemical validation algorithms** - handled by mol-adt service
- **Blockchain transaction logic** - handled by plutus-validator service
- **Backend API development** - assuming FastAPI routes will be implemented
- **Desktop applications** - web-only implementation
- **Advanced 3D modeling** - basic molecular visualization only
- **Real-time collaboration** - single-user interface initially
- **Mobile phone optimization** - tablet-focused responsive design

## Implementation Approach

Building a production-ready Next.js application with TypeScript, following microservices integration patterns established by existing services. Prioritizing Ketcher (open source) for chemical drawing, popular Cardano wallets (Nami, Eternl), and comprehensive real-time validation workflows.

## Phase 1: Project Foundation & Infrastructure

### Overview
Establish the basic Next.js project structure with Bun, TypeScript, and Docker integration following the established patterns.

### Changes Required:

#### 1. Project Initialization
**Directory**: `packages/frontend/`
**Changes**: Create complete Next.js project structure with Bun package management

**Implementation Requirements:**
- Initialize Next.js 14+ with App Router and TypeScript configuration
- Configure Bun as package manager with optimized dependency management
- Set up TailwindCSS with custom design tokens for scientific applications
- Implement multi-stage Dockerfile following FastAPI backend pattern (`packages/fastapi-backend/Dockerfile`)
- Configure environment variables for service communication and development/production modes
- Create health check endpoint at `/api/health` following service patterns (`packages/fastapi-backend/app/routers/health.py:18-165`)
- Set up ESLint, Prettier, and TypeScript strict configuration
- Configure hot reload development setup with Docker volume mounting

#### 2. Core Dependencies & Build System
**File**: `packages/frontend/package.json`
**Changes**: Bun-managed dependencies for Next.js, React, TypeScript, and core libraries

**Implementation Requirements:**
- Core framework: Next.js 14+, React 18+, TypeScript 5+
- Styling: TailwindCSS 3+ with scientific design tokens and responsive utilities
- Chemical drawing: Ketcher library for molecular structure editing
- Wallet integration: Cardano wallet connector libraries (@cardano-foundation packages)
- State management: Zustand for global state, TanStack Query for server state
- Form handling: React Hook Form with Zod validation schemas
- Testing: Vitest for unit testing, Playwright for E2E testing
- Build optimization: Bundle analyzer, asset optimization for chemical libraries
- Development tools: Storybook for component development and documentation

#### 3. Environment Configuration
**File**: `packages/frontend/.env.local`
**Changes**: Environment variables for service integration and feature flags

**Implementation Requirements:**
- API endpoint configuration for FastAPI backend integration
- Cardano network configuration (testnet/mainnet) with RPC endpoints
- IPFS gateway URLs for content retrieval and image display
- Feature flags for experimental features and gradual rollout
- Authentication configuration for JWT token handling
- Chemical library configuration and license keys if needed
- Performance monitoring and analytics configuration
- Error reporting and logging service integration

### Success Criteria:

**Automated Verification**
- [ ] `cd packages/frontend && bun install` succeeds without errors
- [ ] `cd packages/frontend && bun run build` produces optimized production build
- [ ] `docker compose up frontend` starts service successfully on port 3000
- [ ] Health check endpoint `/api/health` returns 200 status
- [ ] TypeScript compilation passes with no errors
- [ ] Linting passes with configured ESLint rules

**Manual Verification**
- [ ] Next.js development server accessible at http://localhost:3000
- [ ] Basic page renders without JavaScript errors in browser console
- [ ] TailwindCSS styles compile and apply correctly
- [ ] Docker container starts and stops cleanly
- [ ] Environment variables load correctly in development and production
- [ ] Hot reload works for both code and style changes

## Phase 2: Core UI Components & Design System

### Overview
Build the foundational component library and design system optimized for scientific applications and chemical data visualization.

### Changes Required:

#### 1. Component Library Foundation
**Directory**: `packages/frontend/src/components/`
**Changes**: Headless component library with scientific design language

**Implementation Requirements:**
- Base components: Button, Input, Modal, Card, Table with scientific styling
- Layout components: Header, Sidebar, Main content area with responsive grid
- Navigation: Scientific application navigation patterns with breadcrumbs
- Form components: Multi-step forms for chemical reaction submission workflows
- Data display: Tables, grids, and lists optimized for chemical data presentation
- Loading states: Skeleton screens and spinners for async operations
- Error boundaries: Graceful error handling with user-friendly error displays
- Accessibility: WCAG 2.1 AA compliance with keyboard navigation and screen reader support

#### 2. Typography & Design Tokens
**File**: `packages/frontend/tailwind.config.js`
**Changes**: Scientific application design system with chemistry-focused color schemes

**Implementation Requirements:**
- Typography scale optimized for chemical formulas and scientific notation
- Color system with chemical element colors and validation state indicators
- Spacing system for dense scientific data layouts
- Component variants for different data types (molecular, reaction, validation)
- Dark mode support with appropriate contrast ratios for chemical visualization
- Print-friendly styles for chemical structure documentation
- Animation tokens for micro-interactions and state transitions
- Responsive breakpoints optimized for tablet chemistry work

#### 3. Layout System
**File**: `packages/frontend/src/app/layout.tsx`
**Changes**: Root layout with authentication, navigation, and global state

**Implementation Requirements:**
- Application shell with header, sidebar navigation, and main content areas
- Authentication-aware layout with wallet connection status display
- Global navigation for reaction submission, browsing, and user dashboard
- Responsive layout that works on tablets and desktop devices
- Loading state management during initial app hydration
- Error boundary implementation with fallback UI for component failures
- SEO optimization with proper meta tags and structured data
- Progressive web app configuration for offline capabilities

### Success Criteria:

**Automated Verification**
- [ ] Component library builds without TypeScript errors
- [ ] Storybook renders all components correctly
- [ ] Accessibility tests pass for core components
- [ ] Design tokens compile correctly in TailwindCSS
- [ ] Responsive design works across all configured breakpoints

**Manual Verification**
- [ ] Design system components render correctly in different states
- [ ] Navigation works smoothly between sections
- [ ] Responsive layout adapts properly on tablet and desktop
- [ ] Dark mode toggle works without visual glitches
- [ ] Keyboard navigation works for all interactive elements
- [ ] Screen reader announcements are appropriate for scientific content

## Phase 3: Chemical Drawing Integration

### Overview
Integrate Ketcher chemical drawing library with real-time validation and molecular structure management.

### Changes Required:

#### 1. Ketcher Integration
**File**: `packages/frontend/src/components/chemical/`
**Changes**: Ketcher chemical editor with custom configuration for organic chemistry

**Implementation Requirements:**
- Ketcher library integration with React component wrapper
- Custom toolbar configuration optimized for common organic chemistry structures
- SMILES/SELFIES export functionality with format validation
- Real-time molecular validation during drawing with visual feedback
- Undo/redo functionality for chemical structure modifications
- Structure templates for common chemical building blocks
- Import/export support for chemical file formats (MOL, SDF)
- Touch-friendly interface optimized for tablet chemistry work

#### 2. Molecular Validation Components
**Directory**: `packages/frontend/src/components/validation/`
**Changes**: Real-time validation UI with error highlighting and correction suggestions

**Implementation Requirements:**
- Live validation feedback during molecular drawing with <200ms response time
- Visual error highlighting for problematic atoms and bonds in chemical structures
- Validation result display with detailed error messages and correction suggestions
- Molecular property calculation display (molecular weight, formula, etc.)
- Validation history tracking for iterative structure refinement
- Batch validation for multiple molecular structures
- Export validation reports in multiple formats for documentation
- Integration with mol-adt service for server-side validation logic

#### 3. Molecular Structure Viewer
**File**: `packages/frontend/src/components/chemical/MoleculeViewer.tsx`
**Changes**: 2D/3D molecular structure visualization with interactive controls

**Implementation Requirements:**
- High-performance 2D molecular structure rendering for reaction displays
- Interactive 3D molecular visualization for detailed structure analysis
- Zoom, pan, and rotation controls for molecular structure exploration
- Structure comparison view for reactants vs products analysis
- Molecular property overlay display (charges, bond orders, stereochemistry)
- Structure highlighting for validation errors and warnings
- Screenshot and export functionality for documentation and sharing
- Performance optimization for rendering complex molecular structures

### Success Criteria:

**Automated Verification**
- [ ] Ketcher library loads without JavaScript errors
- [ ] Chemical structure import/export functions work correctly
- [ ] Molecular validation API integration tests pass
- [ ] Component renders correctly in different screen sizes

**Manual Verification**
- [ ] Chemical drawing tools work smoothly on tablets with touch input
- [ ] Real-time validation provides immediate feedback during drawing
- [ ] SMILES export produces valid chemical notation
- [ ] 3D molecular viewer renders structures correctly
- [ ] Error highlighting clearly identifies problematic structures
- [ ] Chemical structure templates load and insert correctly

## Phase 4: API Integration & Authentication

### Overview
Implement comprehensive API client for FastAPI backend integration with authentication, error handling, and real-time features.

### Changes Required:

#### 1. API Client Implementation
**File**: `packages/frontend/src/lib/api/`
**Changes**: Typed API client with error handling and retry logic

**Implementation Requirements:**
- TypeScript API client with full type safety for all backend endpoints
- Authentication token management with automatic refresh and secure storage
- Error handling with user-friendly error messages and retry mechanisms
- Request/response interceptors for correlation ID tracking and logging
- Rate limiting and request queuing for optimal API performance
- Offline support with request queueing for network interruptions
- API response caching strategy for frequently accessed chemical data
- Integration with backend health check endpoints for service monitoring

#### 2. Authentication System
**Directory**: `packages/frontend/src/lib/auth/`
**Changes**: JWT authentication with Cardano wallet integration

**Implementation Requirements:**
- JWT token management with secure storage and automatic refresh
- Cardano wallet connection using CIP-30 standard integration
- Multi-wallet support for popular wallets (Nami, Eternl prioritized)
- Wallet state management with persistent connection across sessions
- Authentication error handling with clear user feedback
- Session timeout handling with graceful reconnection prompts
- User profile management with research interests and institution data
- Logout functionality with complete session cleanup

#### 3. Real-time Features
**File**: `packages/frontend/src/lib/realtime/`
**Changes**: WebSocket or Server-Sent Events for live validation feedback

**Implementation Requirements:**
- Real-time validation updates during chemical structure drawing
- Live status updates for reaction submission and blockchain validation
- WebSocket connection management with automatic reconnection
- Real-time notification system for validation completion and errors
- Live collaboration indicators for future multi-user features
- Real-time dashboard updates for reaction status and validation progress
- Connection status indicators with fallback to polling for reliability
- Performance optimization to minimize real-time update overhead

### Success Criteria:

**Automated Verification**
- [ ] API client passes integration tests with FastAPI backend
- [ ] Authentication flow completes successfully with JWT tokens
- [ ] Wallet connection works with mock wallet provider
- [ ] Real-time validation updates work without memory leaks
- [ ] Error handling covers all API failure scenarios

**Manual Verification**
- [ ] User can successfully connect Cardano wallet and authenticate
- [ ] API calls provide appropriate loading states and error messages
- [ ] Real-time validation updates appear immediately during drawing
- [ ] Session management works correctly across browser refreshes
- [ ] Wallet disconnection and reconnection works smoothly
- [ ] API errors display user-friendly messages with recovery options

## Phase 5: Reaction Workflow Implementation

### Overview
Build the complete reaction submission workflow from molecular drawing to blockchain validation with comprehensive progress tracking.

### Changes Required:

#### 1. Reaction Submission Interface
**Directory**: `packages/frontend/src/app/submit/`
**Changes**: Multi-step reaction submission workflow with guided user experience

**Implementation Requirements:**
- Multi-step form for reactants → products → conditions → submission workflow
- Drag-and-drop molecular structure management for complex reactions
- Reaction condition input with standard chemistry parameter controls
- Real-time reaction balancing validation with stoichiometry checking
- Draft saving functionality to prevent data loss during long editing sessions
- Reaction template system for common organic chemistry reaction types
- Batch reaction submission for high-throughput chemistry workflows
- Progress tracking with clear visual indicators for each validation step

#### 2. Validation Pipeline Interface
**File**: `packages/frontend/src/components/validation/ValidationPipeline.tsx`
**Changes**: Real-time validation progress with detailed status tracking

**Implementation Requirements:**
- Step-by-step validation progress display with time estimates
- Live status updates from mol-adt and plutus-validator services
- Detailed error reporting with specific correction suggestions for failures
- Validation retry mechanisms with exponential backoff for resilience
- Historical validation data display for reaction optimization workflows
- Validation metrics and analytics for research workflow optimization
- Integration with IPFS for storing and retrieving validation artifacts
- Export functionality for validation reports and chemical documentation

#### 3. Transaction Management
**Directory**: `packages/frontend/src/components/blockchain/`
**Changes**: Cardano transaction interface with clear metadata and cost estimation

**Implementation Requirements:**
- Transaction preview with clear metadata display before wallet signing
- Cost estimation display with ADA amounts and fee calculations
- Transaction status tracking from submission to blockchain confirmation
- Transaction history with links to Cardano blockchain explorer
- Error handling for transaction failures with retry and recovery options
- Multi-signature transaction support for institutional research workflows
- Transaction batch processing for multiple reaction submissions
- Blockchain network status monitoring with clear user notifications

### Success Criteria:

**Automated Verification**
- [ ] Reaction submission workflow completes without errors
- [ ] Validation pipeline integrates correctly with backend services
- [ ] Transaction preview generates correct metadata
- [ ] All form validation rules work correctly
- [ ] Draft saving and loading functionality works reliably

**Manual Verification**
- [ ] User can successfully submit complete reaction from start to finish
- [ ] Validation progress updates provide clear feedback on status
- [ ] Transaction signing works smoothly with connected Cardano wallet
- [ ] Error messages provide actionable correction suggestions
- [ ] Draft reactions save and restore correctly across sessions
- [ ] Blockchain confirmation displays correctly with explorer links

## Phase 6: Data Visualization & Discovery

### Overview
Implement comprehensive reaction browsing, search, and data visualization features for chemistry research and discovery.

### Changes Required:

#### 1. Reaction Browser
**Directory**: `packages/frontend/src/app/reactions/`
**Changes**: Searchable, filterable reaction database with advanced chemistry search

**Implementation Requirements:**
- Grid and list view for reaction browsing with chemical structure thumbnails
- Advanced search functionality with chemical substructure and similarity search
- Filter system for reaction types, validation status, and research categories
- Pagination and infinite scroll for large reaction datasets
- Sorting options by date, popularity, validation score, and chemical properties
- Favorite reactions system with user collections and tagging
- Export functionality for search results in multiple formats
- Integration with IPFS for high-resolution chemical structure images

#### 2. Reaction Detail View
**File**: `packages/frontend/src/app/reactions/[id]/page.tsx`
**Changes**: Comprehensive reaction details with full chemical and blockchain information

**Implementation Requirements:**
- Complete molecular structure display with interactive 2D/3D visualization
- Reaction conditions display with experimental parameters and metadata
- Validation history timeline with detailed results from each validation step
- Blockchain verification section with transaction details and proofs
- IPFS content links for accessing original chemical data and documentation
- Related reactions suggestions based on chemical similarity and structure
- Download options for chemical data in standard formats (MOL, SDF, JSON)
- Social features for reaction commenting and researcher collaboration

#### 3. User Dashboard
**Directory**: `packages/frontend/src/app/dashboard/`
**Changes**: Personal chemistry research dashboard with analytics and workflow management

**Implementation Requirements:**
- Personal reaction submission history with status tracking and analytics
- Research workflow management with draft reactions and ongoing validations
- Validation metrics and success rate analytics for research optimization
- Collaboration tools for sharing reactions with research teams
- Research interests and notification preferences management
- Integration with institutional research profiles and publication systems
- Export functionality for research reports and academic documentation
- Performance analytics for reaction submission and validation workflows

### Success Criteria:

**Automated Verification**
- [ ] Search functionality returns correct results for chemical queries
- [ ] Pagination and filtering work correctly with large datasets
- [ ] Dashboard displays accurate user analytics and statistics
- [ ] Export functionality generates valid chemical data files
- [ ] All data visualization components render without performance issues

**Manual Verification**
- [ ] User can discover relevant reactions through search and browsing
- [ ] Reaction detail pages provide comprehensive chemical and blockchain information
- [ ] Dashboard provides useful insights for chemistry research workflows
- [ ] Chemical structure visualization works correctly in detail views
- [ ] Export features produce usable data for external chemistry tools
- [ ] Navigation between discovery features works smoothly

## Performance Considerations

### Bundle Optimization
- Code splitting for Ketcher chemical library to reduce initial bundle size
- Lazy loading for advanced features like 3D molecular visualization
- Asset optimization for chemical structure images and thumbnails
- CDN integration for static chemical library resources

### Real-time Performance
- Debounced validation requests to prevent API overload during drawing
- Optimistic UI updates for improved perceived performance
- Background service worker for validation result caching
- WebSocket connection pooling for efficient real-time updates

### Chemical Data Handling
- Efficient SMILES parsing and validation with worker threads
- Image caching strategy for molecular structure thumbnails
- Pagination for large chemical datasets with virtual scrolling
- Memory management for complex 3D molecular visualizations

## Migration Notes

### Directory Structure Alignment
Update Docker Compose configuration to use consistent directory naming if needed, or ensure `packages/frontend/` is used consistently across all configuration files.

### Environment Variables
Coordinate with backend team to ensure consistent environment variable naming and API endpoint configuration across development and production environments.

### Data Format Compatibility
Ensure chemical data export formats are compatible with existing chemistry tools and workflows used by research teams.

## References

* Original ticket: `specifications/3. nextjs-frontend/0. initial-setup/feature.md`
* FastAPI backend patterns: `packages/fastapi-backend/app/main.py:57`
* Docker configuration: `docker-compose.yml:148-164`
* mol-adt integration: `packages/fastapi-backend/app/clients/mol_adt.py:43-286`
* plutus-validator integration: `packages/fastapi-backend/app/clients/plutus_validator.py:36-305`
* Infrastructure patterns: `docker-compose.override.yml`
* Package management standards: `CLAUDE.md`