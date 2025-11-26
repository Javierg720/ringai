# Synergy AI - Streamlit Pages

This directory contains all Streamlit pages for the Synergy AI web interface.

## Pages Overview

### 1. Dashboard (`1_Dashboard.py`)
**541 lines** - Main overview page
- Real-time call statistics and metrics
- Active campaigns monitoring
- Recent call activity
- System health indicators
- Quick access to key features

### 2. Campaigns (`2_Campaigns.py`)
**503 lines** - Campaign management
- Create and edit campaigns
- Configure campaign settings (bot count, ratio)
- Start/pause/stop campaigns
- View campaign statistics and performance
- Campaign status monitoring

### 3. Leads (`3_Leads.py`)
**638 lines** - Lead management
- Import leads from CSV
- Manual lead entry
- Assign leads to campaigns
- View lead status and history
- Search and filter leads
- Export lead data

### 4. Live Calls (`4_Live_Calls.py`)
**462 lines** - Live call monitoring
- Real-time call monitoring dashboard
- Active call list with status
- WebPhone integration for manual dialing
- Call controls (hangup, transfer)
- Live call statistics

### 5. Call History (`5_Call_History.py`)
**277 lines** - Call history and analytics
- Searchable call history table
- Columns: Date, Phone, Duration, Disposition, Bot ID, Campaign
- Filter by date range, disposition, campaign
- Recording playback button (if recording exists)
- CSV export functionality
- Click row to see full transcript

### 6. DNC (Do Not Call) (`6_DNC.py`)
**276 lines** - DNC list management
- DNC list table with Phone, Reason, Date Added
- CSV import/export functionality
- Manual add form (phone + reason)
- Delete button per row
- Search functionality
- Bulk import with progress tracking

### 7. Agents (`7_Agents.py`)
**361 lines** - AI agent configuration
- List of configured AI agents
- Create/Edit agent form with:
  - Name
  - Full prompt editor (large text area)
  - {{variable}} helper buttons
  - Piper voice selection dropdown
  - Speed slider (0.5-2.0)
  - Pitch slider (0.5-2.0)
  - Temperature slider (0-1)
  - Interrupt sensitivity slider (0-1)
  - Custom VM message text area
- "Test Live" button to test agent with WebPhone
- Agent management (edit, delete)

### 8. Settings (`8_Settings.py`)
**418 lines** - System configuration
- **API Keys**: Groq API key, Deepgram API key
- **AMI Settings**: Host, Port, Username, Password
- **WebPhone Settings**: Extension, Secret, Context, Transport
- **System Controls**:
  - System information display
  - Password change (requires secret phrase)
  - Restart services
  - Reboot system (secret phrase required)
  - Database backup/restore
  - Clear call history
  - Logout button

## Features

All pages include:
- **iOS 18.2 Dark Mode Styling**: Consistent dark theme with blur effects
- **Database Integration**: Uses `utils.storage.get_db()` for data persistence
- **Responsive Design**: Works on desktop and mobile
- **Error Handling**: Comprehensive validation and error messages
- **Real-time Updates**: Uses Streamlit's reactive model for live updates

## Dependencies

- `streamlit` - Web framework
- `pandas` - Data manipulation
- `utils.storage` - Database operations
- `utils.styling` - iOS 18.2 styling
- `utils.prompts` - Prompt templates and variables (for Agents page)

## Usage

All pages are automatically loaded by Streamlit when running:

```bash
streamlit run Home.py
```

Pages appear in the sidebar navigation in numerical order.

## Database Schema

Pages interact with these database tables:
- `leads` - Lead contact information
- `campaigns` - Campaign configurations
- `call_history` - Historical call records
- `agents` - AI agent configurations
- `dnc_list` - Do Not Call list
- `settings` - System configuration

## Styling

All pages use the iOS 18.2 dark mode theme from `utils.styling`:
- Dark gradient backgrounds
- Translucent cards with blur effects
- Consistent button styles
- Modern form inputs
- Responsive tables
- Status badges and indicators

## Security

- Password-protected settings changes
- Secret phrase required for system operations
- API keys stored securely in database
- Input validation on all forms
- Protection against SQL injection (via parameterized queries)

## Future Enhancements

Potential improvements:
- Real-time WebSocket updates for Live Calls
- Advanced analytics and reporting
- A/B testing for different prompts
- Call recording playback with waveform visualization
- Voice synthesis preview for agents
- Multi-user support with roles and permissions
- Webhook integrations
- Email notifications
- SMS integration
- Calendar integration for appointments
