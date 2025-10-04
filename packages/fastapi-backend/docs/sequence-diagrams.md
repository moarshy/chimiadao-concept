# ChimiaDAO FastAPI Backend - Sequence Diagrams

This document provides sequence diagrams for all API endpoints, showing the flow of requests through the system and interactions with various services.

## 1. Health Endpoints (`/health`)

### GET /health
```mermaid
sequenceDiagram
    participant Client
    participant HealthRouter as Health Router
    participant Database as Database

    Client->>HealthRouter: GET /health
    HealthRouter->>Database: Check connection
    Database-->>HealthRouter: Connection status
    HealthRouter-->>Client: Health status response
```

### GET /health/detailed
```mermaid
sequenceDiagram
    participant Client
    participant HealthRouter as Health Router
    participant Database as Database
    participant MolADT as Mol-ADT Service
    participant Plutus as Plutus Service
    participant IPFS as IPFS Service

    Client->>HealthRouter: GET /health/detailed

    par Check all services
        HealthRouter->>Database: Check connection
        Database-->>HealthRouter: DB status
    and
        HealthRouter->>MolADT: Check health endpoint
        MolADT-->>HealthRouter: Service status
    and
        HealthRouter->>Plutus: Check health endpoint
        Plutus-->>HealthRouter: Service status
    and
        HealthRouter->>IPFS: Check connection
        IPFS-->>HealthRouter: IPFS status
    end

    HealthRouter-->>Client: Detailed health report
```

## 2. Authentication Endpoints (`/auth`)

### POST /auth/register
```mermaid
sequenceDiagram
    participant Client
    participant AuthRouter as Auth Router
    participant PasswordHandler as Password Handler
    participant UserService as User Service
    participant Database as Database
    participant JWTHandler as JWT Handler

    Client->>AuthRouter: POST /auth/register
    AuthRouter->>PasswordHandler: validate_password_strength()
    PasswordHandler-->>AuthRouter: Validation result

    AuthRouter->>UserService: get_user_by_email()
    UserService->>Database: Query user by email
    Database-->>UserService: User result
    UserService-->>AuthRouter: User exists check

    alt User doesn't exist
        AuthRouter->>PasswordHandler: hash_password()
        PasswordHandler-->>AuthRouter: Hashed password

        AuthRouter->>UserService: create_user()
        UserService->>Database: Insert new user
        Database-->>UserService: User created
        UserService-->>AuthRouter: New user object

        AuthRouter->>JWTHandler: create_email_verification_token()
        JWTHandler-->>AuthRouter: Verification token

        AuthRouter-->>Client: Registration success + verification token
    else User exists
        AuthRouter-->>Client: HTTP 409 - Email already registered
    end
```

### POST /auth/login
```mermaid
sequenceDiagram
    participant Client
    participant AuthRouter as Auth Router
    participant UserService as User Service
    participant Database as Database
    participant PasswordHandler as Password Handler
    participant JWTHandler as JWT Handler

    Client->>AuthRouter: POST /auth/login
    AuthRouter->>UserService: get_user_by_email()
    UserService->>Database: Query user by email
    Database-->>UserService: User result
    UserService-->>AuthRouter: User object

    alt User found
        AuthRouter->>PasswordHandler: verify_password()
        PasswordHandler-->>AuthRouter: Password valid

        alt Password valid and user active
            AuthRouter->>JWTHandler: create_access_token()
            JWTHandler-->>AuthRouter: Access token

            AuthRouter->>JWTHandler: create_refresh_token()
            JWTHandler-->>AuthRouter: Refresh token

            AuthRouter->>UserService: update_last_login()
            UserService->>Database: Update last login
            Database-->>UserService: Update success
            UserService-->>AuthRouter: Success

            AuthRouter-->>Client: Tokens + user info
        else Invalid password or inactive user
            AuthRouter-->>Client: HTTP 401 - Invalid credentials
        end
    else User not found
        AuthRouter-->>Client: HTTP 401 - Invalid credentials
    end
```

### POST /auth/refresh
```mermaid
sequenceDiagram
    participant Client
    participant AuthRouter as Auth Router
    participant JWTHandler as JWT Handler
    participant UserService as User Service
    participant Database as Database

    Client->>AuthRouter: POST /auth/refresh
    AuthRouter->>JWTHandler: decode_token(refresh_token)
    JWTHandler-->>AuthRouter: Token payload

    AuthRouter->>UserService: get_user_by_id()
    UserService->>Database: Query user by ID
    Database-->>UserService: User result
    UserService-->>AuthRouter: User object

    alt User exists and active
        AuthRouter->>JWTHandler: create_access_token()
        JWTHandler-->>AuthRouter: New access token

        AuthRouter-->>Client: New access token + same refresh token
    else User not found or inactive
        AuthRouter-->>Client: HTTP 401 - Invalid refresh token
    end
```

### POST /auth/password/reset
```mermaid
sequenceDiagram
    participant Client
    participant AuthRouter as Auth Router
    participant UserService as User Service
    participant Database as Database
    participant JWTHandler as JWT Handler

    Client->>AuthRouter: POST /auth/password/reset
    AuthRouter->>UserService: get_user_by_email()
    UserService->>Database: Query user by email
    Database-->>UserService: User result
    UserService-->>AuthRouter: User object

    alt User exists and active
        AuthRouter->>JWTHandler: create_password_reset_token()
        JWTHandler-->>AuthRouter: Reset token

        Note over AuthRouter: TODO: Send reset email
        AuthRouter-->>Client: Reset instructions message
    else User not found
        Note over AuthRouter: Return success to prevent email enumeration
        AuthRouter-->>Client: Reset instructions message
    end
```

### POST /auth/password/reset/confirm
```mermaid
sequenceDiagram
    participant Client
    participant AuthRouter as Auth Router
    participant PasswordHandler as Password Handler
    participant JWTHandler as JWT Handler
    participant UserService as User Service
    participant Database as Database

    Client->>AuthRouter: POST /auth/password/reset/confirm
    AuthRouter->>PasswordHandler: validate_password_strength()
    PasswordHandler-->>AuthRouter: Validation result

    AuthRouter->>JWTHandler: get_subject_from_token()
    JWTHandler-->>AuthRouter: Email from token

    AuthRouter->>UserService: get_user_by_email()
    UserService->>Database: Query user by email
    Database-->>UserService: User result
    UserService-->>AuthRouter: User object

    alt Valid token and user exists
        AuthRouter->>PasswordHandler: hash_password()
        PasswordHandler-->>AuthRouter: Hashed password

        AuthRouter->>UserService: update_user_password()
        UserService->>Database: Update password
        Database-->>UserService: Update success
        UserService-->>AuthRouter: Success

        AuthRouter-->>Client: Password reset success
    else Invalid token or user not found
        AuthRouter-->>Client: HTTP 400 - Invalid reset token
    end
```

### POST /auth/email/verify
```mermaid
sequenceDiagram
    participant Client
    participant AuthRouter as Auth Router
    participant JWTHandler as JWT Handler
    participant UserService as User Service
    participant Database as Database

    Client->>AuthRouter: POST /auth/email/verify
    AuthRouter->>JWTHandler: get_subject_from_token()
    JWTHandler-->>AuthRouter: Email from token

    AuthRouter->>UserService: get_user_by_email()
    UserService->>Database: Query user by email
    Database-->>UserService: User result
    UserService-->>AuthRouter: User object

    alt Valid token and user exists
        alt User not already verified
            AuthRouter->>UserService: verify_user_email()
            UserService->>Database: Update is_verified
            Database-->>UserService: Update success
            UserService-->>AuthRouter: Success

            AuthRouter-->>Client: Email verified success
        else User already verified
            AuthRouter-->>Client: Already verified message
        end
    else Invalid token
        AuthRouter-->>Client: HTTP 400 - Invalid verification token
    end
```

### POST /auth/password/change
```mermaid
sequenceDiagram
    participant Client
    participant AuthRouter as Auth Router
    participant AuthDeps as Auth Dependencies
    participant UserService as User Service
    participant Database as Database
    participant PasswordHandler as Password Handler

    Client->>AuthRouter: POST /auth/password/change (with JWT)
    AuthRouter->>AuthDeps: get_current_user()
    AuthDeps->>UserService: get_user_by_id()
    UserService->>Database: Query user by ID
    Database-->>UserService: User result
    UserService-->>AuthDeps: Current user
    AuthDeps-->>AuthRouter: Authenticated user

    AuthRouter->>PasswordHandler: verify_password(current_password)
    PasswordHandler-->>AuthRouter: Password verification

    alt Current password valid
        AuthRouter->>PasswordHandler: validate_password_strength(new_password)
        PasswordHandler-->>AuthRouter: Validation result

        alt New password valid
            AuthRouter->>PasswordHandler: hash_password(new_password)
            PasswordHandler-->>AuthRouter: Hashed password

            AuthRouter->>UserService: update_user_password()
            UserService->>Database: Update password
            Database-->>UserService: Update success
            UserService-->>AuthRouter: Success

            AuthRouter-->>Client: Password changed success
        else Invalid new password
            AuthRouter-->>Client: HTTP 400 - Password requirements
        end
    else Invalid current password
        AuthRouter-->>Client: HTTP 400 - Current password incorrect
    end
```

## 3. User Management Endpoints (`/users`)

### GET /users/profile
```mermaid
sequenceDiagram
    participant Client
    participant UserRouter as User Router
    participant AuthDeps as Auth Dependencies
    participant UserService as User Service
    participant Database as Database

    Client->>UserRouter: GET /users/profile (with JWT)
    UserRouter->>AuthDeps: get_current_user()
    AuthDeps->>UserService: get_user_by_id()
    UserService->>Database: Query user by ID
    Database-->>UserService: User result
    UserService-->>AuthDeps: Current user
    AuthDeps-->>UserRouter: Authenticated user

    UserRouter-->>Client: UserProfile response
```

### GET /users/profile/{user_id}
```mermaid
sequenceDiagram
    participant Client
    participant UserRouter as User Router
    participant AuthDeps as Auth Dependencies
    participant UserService as User Service
    participant Database as Database

    Client->>UserRouter: GET /users/profile/{user_id} (with JWT)
    UserRouter->>AuthDeps: require_admin()
    AuthDeps->>UserService: get_user_by_id() (current user)
    UserService->>Database: Query current user
    Database-->>UserService: Current user result
    UserService-->>AuthDeps: Current user
    AuthDeps-->>UserRouter: Authenticated admin user

    UserRouter->>UserService: get_user_by_id(target_user_id)
    UserService->>Database: Query target user by ID
    Database-->>UserService: Target user result
    UserService-->>UserRouter: Target user object

    alt Target user found
        UserRouter-->>Client: UserProfile response
    else Target user not found
        UserRouter-->>Client: HTTP 404 - User not found
    end
```

### PUT /users/profile
```mermaid
sequenceDiagram
    participant Client
    participant UserRouter as User Router
    participant AuthDeps as Auth Dependencies
    participant UserService as User Service
    participant Database as Database

    Client->>UserRouter: PUT /users/profile (with JWT + profile data)
    UserRouter->>AuthDeps: get_current_user()
    AuthDeps->>UserService: get_user_by_id()
    UserService->>Database: Query user by ID
    Database-->>UserService: User result
    UserService-->>AuthDeps: Current user
    AuthDeps-->>UserRouter: Authenticated user

    Note over UserRouter: Process profile data<br/>(name parsing, field mapping)

    UserRouter->>UserService: update_user_by_id(update_data)
    UserService->>Database: Update user record
    Database-->>UserService: Updated user
    UserService-->>UserRouter: Updated user object

    UserRouter-->>Client: Updated UserProfile response
```

### GET /users/stats
```mermaid
sequenceDiagram
    participant Client
    participant UserRouter as User Router
    participant AuthDeps as Auth Dependencies
    participant UserService as User Service
    participant Database as Database

    Client->>UserRouter: GET /users/stats (with JWT)
    UserRouter->>AuthDeps: get_current_user()
    AuthDeps->>UserService: get_user_by_id()
    UserService->>Database: Query user by ID
    Database-->>UserService: User result
    UserService-->>AuthDeps: Current user
    AuthDeps-->>UserRouter: Authenticated user

    UserRouter->>UserService: get_user_statistics_summary()
    UserService->>Database: Aggregate queries (reactions, molecules, etc.)
    Database-->>UserService: Statistics data
    UserService-->>UserRouter: Statistics summary

    UserRouter-->>Client: UserStats response
```

### GET /users/search
```mermaid
sequenceDiagram
    participant Client
    participant UserRouter as User Router
    participant AuthDeps as Auth Dependencies
    participant UserService as User Service
    participant Database as Database

    Client->>UserRouter: GET /users/search?q=query (with JWT)
    UserRouter->>AuthDeps: require_verified()
    AuthDeps->>UserService: get_user_by_id() (current user)
    UserService->>Database: Query current user
    Database-->>UserService: Current user result
    UserService-->>AuthDeps: Current user
    AuthDeps-->>UserRouter: Authenticated verified user

    Note over UserRouter: Build search parameters<br/>(query, filters, pagination)

    UserRouter->>UserService: search_users(search_params)
    UserService->>Database: Complex search query
    Database-->>UserService: Matching users
    UserService-->>UserRouter: User list

    Note over UserRouter: Filter sensitive data<br/>(hide admin status, last_login)

    UserRouter-->>Client: List[UserProfile] response
```

### DELETE /users/profile
```mermaid
sequenceDiagram
    participant Client
    participant UserRouter as User Router
    participant AuthDeps as Auth Dependencies
    participant UserService as User Service
    participant Database as Database

    Client->>UserRouter: DELETE /users/profile (with JWT)
    UserRouter->>AuthDeps: get_current_user()
    AuthDeps->>UserService: get_user_by_id()
    UserService->>Database: Query user by ID
    Database-->>UserService: User result
    UserService-->>AuthDeps: Current user
    AuthDeps-->>UserRouter: Authenticated user

    UserRouter->>UserService: deactivate_user()
    UserService->>Database: Update is_active = false
    Database-->>UserService: Update success
    UserService-->>UserRouter: Success

    UserRouter-->>Client: Account deactivated success
```

### POST /users/reactivate/{user_id}
```mermaid
sequenceDiagram
    participant Client
    participant UserRouter as User Router
    participant AuthDeps as Auth Dependencies
    participant UserService as User Service
    participant Database as Database

    Client->>UserRouter: POST /users/reactivate/{user_id} (with JWT)
    UserRouter->>AuthDeps: require_admin()
    AuthDeps->>UserService: get_user_by_id() (current user)
    UserService->>Database: Query current user
    Database-->>UserService: Current user result
    UserService-->>AuthDeps: Current user
    AuthDeps-->>UserRouter: Authenticated admin user

    UserRouter->>UserService: get_user_by_id(target_user_id)
    UserService->>Database: Query target user by ID
    Database-->>UserService: Target user result
    UserService-->>UserRouter: Target user object

    alt Target user found
        UserRouter->>UserService: reactivate_user()
        UserService->>Database: Update is_active = true
        Database-->>UserService: Updated user
        UserService-->>UserRouter: Reactivated user

        UserRouter-->>Client: User reactivated success
    else Target user not found
        UserRouter-->>Client: HTTP 404 - User not found
    end
```

### GET /users/admin/list
```mermaid
sequenceDiagram
    participant Client
    participant UserRouter as User Router
    participant AuthDeps as Auth Dependencies
    participant UserService as User Service
    participant Database as Database

    Client->>UserRouter: GET /users/admin/list?include_inactive=false (with JWT)
    UserRouter->>AuthDeps: require_admin()
    AuthDeps->>UserService: get_user_by_id() (current user)
    UserService->>Database: Query current user
    Database-->>UserService: Current user result
    UserService-->>AuthDeps: Current user
    AuthDeps-->>UserRouter: Authenticated admin user

    Note over UserRouter: Build search parameters<br/>(active_only, pagination)

    UserRouter->>UserService: search_users(search_params)
    UserService->>Database: Admin search query
    Database-->>UserService: All matching users
    UserService-->>UserRouter: Full user list

    Note over UserRouter: Include all admin data<br/>(admin status, last_login)

    UserRouter-->>Client: List[UserProfile] response (full admin info)
```

## 4. Molecule Validation Endpoints (`/molecules`)

### POST /molecules/validate
```mermaid
sequenceDiagram
    participant Client
    participant MoleculeRouter as Molecule Router
    participant MolADTClient as Mol-ADT Client
    participant MolADTService as Mol-ADT Service
    participant Database as Database

    Client->>MoleculeRouter: POST /molecules/validate (SMILES + options)

    Note over MoleculeRouter: Start performance timer<br/>Generate correlation ID

    MoleculeRouter->>MolADTClient: validate_molecule()
    MolADTClient->>MolADTService: HTTP POST /validate
    MolADTService-->>MolADTClient: Validation result
    MolADTClient-->>MoleculeRouter: Structured validation response

    Note over MoleculeRouter: Transform response format<br/>Extract properties & errors<br/>Calculate performance metrics

    MoleculeRouter-->>Client: MoleculeValidationResult
```

### POST /molecules/validate/quick
```mermaid
sequenceDiagram
    participant Client
    participant MoleculeRouter as Molecule Router
    participant MolADTClient as Mol-ADT Client
    participant MolADTService as Mol-ADT Service

    Client->>MoleculeRouter: POST /molecules/validate/quick (SMILES only)

    Note over MoleculeRouter: Start performance timer<br/>Generate correlation ID

    MoleculeRouter->>MolADTClient: quick_validate()
    MolADTClient->>MolADTService: HTTP POST /validate/quick
    MolADTService-->>MolADTClient: Basic validation result
    MolADTClient-->>MoleculeRouter: Basic validation response

    Note over MoleculeRouter: Transform to basic result<br/>(no extensive properties)

    alt Service available
        MoleculeRouter-->>Client: MoleculeValidationResult (basic)
    else Service unavailable
        MoleculeRouter-->>Client: MoleculeValidationResult (is_valid=false, errors)
    end
```

### POST /molecules/properties
```mermaid
sequenceDiagram
    participant Client
    participant MoleculeRouter as Molecule Router
    participant MolADTClient as Mol-ADT Client
    participant MolADTService as Mol-ADT Service

    Client->>MoleculeRouter: POST /molecules/properties (SMILES + property list)

    Note over MoleculeRouter: Start performance timer<br/>Generate correlation ID

    MoleculeRouter->>MolADTClient: calculate_properties()
    MolADTClient->>MolADTService: HTTP POST /properties
    MolADTService-->>MolADTClient: Calculated properties
    MolADTClient-->>MoleculeRouter: Properties result

    MoleculeRouter-->>Client: Property calculation results
```

### GET /molecules/samples
```mermaid
sequenceDiagram
    participant Client
    participant MoleculeRouter as Molecule Router
    participant MolADTClient as Mol-ADT Client
    participant MolADTService as Mol-ADT Service

    Client->>MoleculeRouter: GET /molecules/samples

    Note over MoleculeRouter: Generate correlation ID

    MoleculeRouter->>MolADTClient: get_sample_molecules()
    MolADTClient->>MolADTService: HTTP GET /samples
    MolADTService-->>MolADTClient: Sample molecules list
    MolADTClient-->>MoleculeRouter: Samples list

    MoleculeRouter-->>Client: List[dict] sample molecules
```

### GET /molecules/samples/{molecule_name}
```mermaid
sequenceDiagram
    participant Client
    participant MoleculeRouter as Molecule Router
    participant MolADTClient as Mol-ADT Client
    participant MolADTService as Mol-ADT Service

    Client->>MoleculeRouter: GET /molecules/samples/{molecule_name}

    Note over MoleculeRouter: Generate correlation ID

    MoleculeRouter->>MolADTClient: get_sample_molecule(name)
    MolADTClient->>MolADTService: HTTP GET /samples/{name}

    alt Sample found
        MolADTService-->>MolADTClient: Sample molecule data
        MolADTClient-->>MoleculeRouter: Molecule data
        MoleculeRouter-->>Client: Sample molecule dict
    else Sample not found
        MolADTService-->>MolADTClient: HTTP 404
        MolADTClient-->>MoleculeRouter: Not found error
        MoleculeRouter-->>Client: HTTP 404 - Sample not found
    end
```

## 5. Chemical Reaction Endpoints (`/reactions`)

### POST /reactions/validate
```mermaid
sequenceDiagram
    participant Client
    participant ReactionRouter as Reaction Router
    participant ReactionService as Reaction Service
    participant ValidationOrchestrator as Validation Orchestrator
    participant MolADTClient as Mol-ADT Client
    participant PlutusClient as Plutus Client
    participant IPFSService as IPFS Service
    participant Database as Database
    participant BackgroundTasks as Background Tasks

    Client->>ReactionRouter: POST /reactions/validate (reaction data)

    Note over ReactionRouter: Start performance timer<br/>Generate correlation ID<br/>Parse reaction complexity

    ReactionRouter->>ValidationOrchestrator: Initialize orchestrator
    ReactionRouter->>ReactionService: create_reaction_from_validation_request()
    ReactionService->>Database: INSERT reaction record
    Database-->>ReactionService: Reaction created
    ReactionService-->>ReactionRouter: Reaction object

    alt Simple reaction (≤3 reactants/products)
        ReactionRouter->>ValidationOrchestrator: validate_reaction_sync()

        par Parallel validation
            ValidationOrchestrator->>MolADTClient: validate_molecules()
            MolADTClient-->>ValidationOrchestrator: Molecule validation results
        and
            ValidationOrchestrator->>MolADTClient: analyze_reaction()
            MolADTClient-->>ValidationOrchestrator: Reaction feasibility
        and
            opt If blockchain requested
                ValidationOrchestrator->>PlutusClient: validate_reaction()
                PlutusClient-->>ValidationOrchestrator: Blockchain validation
            end
        and
            ValidationOrchestrator->>IPFSService: store_reaction_data()
            IPFSService-->>ValidationOrchestrator: IPFS hash
        end

        ValidationOrchestrator->>ReactionService: update_reaction_status()
        ReactionService->>Database: UPDATE reaction
        Database-->>ReactionService: Update success
        ReactionService-->>ValidationOrchestrator: Success
        ValidationOrchestrator-->>ReactionRouter: Validation results

        ReactionRouter-->>Client: ReactionValidationResponse (completed)

    else Complex reaction (>3 reactants/products)
        ReactionRouter->>BackgroundTasks: add_task(validate_reaction_async)
        BackgroundTasks-->>ReactionRouter: Task queued

        ReactionRouter-->>Client: ReactionValidationResponse (processing, estimated_time=30s)

        Note over BackgroundTasks: Async validation continues<br/>in background using same<br/>validation orchestrator flow
    end
```

### POST /reactions/analyze
```mermaid
sequenceDiagram
    participant Client
    participant ReactionRouter as Reaction Router
    participant MolADTClient as Mol-ADT Client
    participant MolADTService as Mol-ADT Service

    Client->>ReactionRouter: POST /reactions/analyze (reaction data)

    Note over ReactionRouter: Start performance timer<br/>Generate correlation ID

    ReactionRouter->>MolADTClient: analyze_reaction()
    MolADTClient->>MolADTService: HTTP POST /analyze
    Note over MolADTService: Reaction feasibility analysis<br/>Stoichiometry validation<br/>Thermodynamic calculations
    MolADTService-->>MolADTClient: Analysis results
    MolADTClient-->>ReactionRouter: Reaction analysis

    ReactionRouter-->>Client: Reaction feasibility analysis
```

### GET /reactions/{reaction_id}/status
```mermaid
sequenceDiagram
    participant Client
    participant ReactionRouter as Reaction Router
    participant ReactionService as Reaction Service
    participant Database as Database

    Client->>ReactionRouter: GET /reactions/{reaction_id}/status

    Note over ReactionRouter: Generate correlation ID

    ReactionRouter->>ReactionService: get_reaction_by_id()
    ReactionService->>Database: Query reaction by ID
    Database-->>ReactionService: Reaction result
    ReactionService-->>ReactionRouter: Reaction object

    alt Reaction found
        ReactionRouter->>ReactionService: get_reaction_validation_history()
        ReactionService->>Database: Query validation results
        Database-->>ReactionService: Validation history
        ReactionService-->>ReactionRouter: Validation results

        Note over ReactionRouter: Build status response<br/>(status, validation results, IPFS hash, etc.)

        ReactionRouter-->>Client: Reaction status dict
    else Reaction not found
        ReactionRouter-->>Client: HTTP 404 - Reaction not found
    end
```

### GET /reactions
```mermaid
sequenceDiagram
    participant Client
    participant ReactionRouter as Reaction Router
    participant ReactionService as Reaction Service
    participant Database as Database

    Client->>ReactionRouter: GET /reactions?skip=0&limit=100&status_filter=completed

    Note over ReactionRouter: Generate correlation ID<br/>Parse query parameters

    ReactionRouter->>ReactionService: list_reactions()
    ReactionService->>Database: Query reactions (filtered, paginated)
    Database-->>ReactionService: Reaction list
    ReactionService-->>ReactionRouter: ChemicalReaction list

    ReactionRouter-->>Client: List[ChemicalReactionRead]
```

### GET /reactions/{reaction_id}
```mermaid
sequenceDiagram
    participant Client
    participant ReactionRouter as Reaction Router
    participant ReactionService as Reaction Service
    participant Database as Database

    Client->>ReactionRouter: GET /reactions/{reaction_id}

    Note over ReactionRouter: Generate correlation ID

    ReactionRouter->>ReactionService: get_reaction_by_id()
    ReactionService->>Database: Query reaction by ID
    Database-->>ReactionService: Reaction result
    ReactionService-->>ReactionRouter: Reaction object

    alt Reaction found
        ReactionRouter-->>Client: ChemicalReactionRead
    else Reaction not found
        ReactionRouter-->>Client: HTTP 404 - Reaction not found
    end
```

## 6. Background Task Endpoints (`/tasks`)

### GET /tasks
```mermaid
sequenceDiagram
    participant Client
    participant TaskRouter as Background Task Router
    participant TaskManager as Background Task Manager

    Client->>TaskRouter: GET /tasks?status=running&type=reaction_validation&limit=50

    Note over TaskRouter: Parse query filters<br/>(status, type, limit)

    TaskRouter->>TaskManager: list_tasks(filters)
    TaskManager-->>TaskRouter: Filtered task list

    Note over TaskRouter: Convert to API response format

    TaskRouter-->>Client: List[BackgroundTask] (as dicts)
```

### GET /tasks/{task_id}
```mermaid
sequenceDiagram
    participant Client
    participant TaskRouter as Background Task Router
    participant TaskManager as Background Task Manager

    Client->>TaskRouter: GET /tasks/{task_id}

    TaskRouter->>TaskManager: get_task(task_id)
    TaskManager-->>TaskRouter: Task object

    alt Task found
        Note over TaskRouter: Convert to API response format
        TaskRouter-->>Client: BackgroundTask dict
    else Task not found
        TaskRouter-->>Client: HTTP 404 - Task not found
    end
```

### DELETE /tasks/{task_id}
```mermaid
sequenceDiagram
    participant Client
    participant TaskRouter as Background Task Router
    participant TaskManager as Background Task Manager

    Client->>TaskRouter: DELETE /tasks/{task_id}

    TaskRouter->>TaskManager: cancel_task(task_id)

    alt Task exists and is running
        TaskManager->>TaskManager: Cancel asyncio task
        TaskManager->>TaskManager: Update task status to cancelled
        TaskManager-->>TaskRouter: Cancellation success
        TaskRouter-->>Client: Task cancelled success
    else Task not found or not running
        TaskManager-->>TaskRouter: Cancellation failed
        TaskRouter-->>Client: HTTP 404 - Task not found or not cancellable
    end
```

### GET /tasks/stats
```mermaid
sequenceDiagram
    participant Client
    participant TaskRouter as Background Task Router
    participant TaskManager as Background Task Manager

    Client->>TaskRouter: GET /tasks/stats

    TaskRouter->>TaskManager: get_task_statistics()

    Note over TaskManager: Calculate statistics:<br/>- Total tasks by status<br/>- Tasks by type<br/>- Average duration<br/>- Currently running count

    TaskManager-->>TaskRouter: Statistics dict

    TaskRouter-->>Client: Task statistics
```

### POST /tasks/cleanup
```mermaid
sequenceDiagram
    participant Client
    participant TaskRouter as Background Task Router
    participant TaskManager as Background Task Manager

    Client->>TaskRouter: POST /tasks/cleanup?max_age_hours=24

    Note over TaskRouter: Parse max_age_hours parameter

    TaskRouter->>TaskManager: cleanup_completed_tasks(max_age_hours)

    Note over TaskManager: Find old completed/failed tasks<br/>Remove tasks older than cutoff<br/>Count removed tasks

    TaskManager-->>TaskRouter: Cleanup results (count removed)

    TaskRouter-->>Client: Cleanup success message + count
```

## Service Architecture Overview

```mermaid
graph TB
    subgraph "External Services"
        MolADT[Mol-ADT Service<br/>:3002]
        Plutus[Plutus Validator<br/>:3001]
        IPFS[IPFS Node<br/>:5001]
        Cardano[Cardano Testnet]
    end

    subgraph "FastAPI Backend :8000"
        subgraph "Routers"
            HealthR[Health Router]
            AuthR[Auth Router]
            UserR[User Router]
            MolR[Molecule Router]
            ReactionR[Reaction Router]
            TaskR[Task Router]
        end

        subgraph "Services"
            UserSvc[User Service]
            ReactionSvc[Reaction Service]
            OrchSvc[Validation Orchestrator]
            TaskMgr[Background Task Manager]
        end

        subgraph "Clients"
            MolClient[Mol-ADT Client]
            PlutusClient[Plutus Client]
            IPFSClient[IPFS Client]
        end

        subgraph "Auth & Utils"
            AuthDeps[Auth Dependencies]
            JWTHandler[JWT Handler]
            PwdHandler[Password Handler]
        end

        DB[(PostgreSQL<br/>Database)]
    end

    Client[Frontend Client<br/>:3000] --> HealthR
    Client --> AuthR
    Client --> UserR
    Client --> MolR
    Client --> ReactionR
    Client --> TaskR

    AuthR --> UserSvc
    UserR --> UserSvc
    ReactionR --> ReactionSvc
    ReactionR --> OrchSvc
    TaskR --> TaskMgr

    MolR --> MolClient
    OrchSvc --> MolClient
    OrchSvc --> PlutusClient
    OrchSvc --> IPFSClient

    UserSvc --> DB
    ReactionSvc --> DB

    AuthR --> AuthDeps
    UserR --> AuthDeps
    AuthDeps --> JWTHandler
    AuthR --> PwdHandler

    MolClient --> MolADT
    PlutusClient --> Plutus
    PlutusClient --> Cardano
    IPFSClient --> IPFS
```

## Notes

- **Authentication**: JWT-based authentication with refresh tokens
- **Authorization**: Role-based access (admin, verified user requirements)
- **Background Processing**: Complex reactions processed asynchronously
- **Error Handling**: Comprehensive error responses with correlation IDs
- **External Services**: Integration with Mol-ADT, Plutus, and IPFS services
- **Database**: PostgreSQL with async SQLAlchemy operations
- **Performance**: Optimized for <200ms molecule validation, <2s reaction validation
- **Scalability**: Background task system for handling complex computations
