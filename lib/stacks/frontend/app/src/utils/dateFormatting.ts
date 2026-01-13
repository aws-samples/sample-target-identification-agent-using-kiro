/**
 * Date formatting utilities for research sessions
 */

export interface FormattedDate {
  display: string;      // User-friendly display format (e.g., "Jan 15, 2025")
  raw: string | null;   // Raw ISO-8601 timestamp for sorting
  full: string;         // Full timestamp for tooltips
}

/**
 * Safely format a timestamp for display
 * 
 * @param timestamp - ISO-8601 timestamp string or undefined
 * @returns Formatted date object with display, raw, and full values
 */
export function formatSessionDate(timestamp: string | undefined | null): FormattedDate {
  // Handle missing timestamp
  if (!timestamp) {
    console.warn('[Date Formatting] Missing timestamp:', timestamp);
    return {
      display: 'N/A',
      raw: null,
      full: 'No timestamp available'
    };
  }

  try {
    // Parse the timestamp
    const date = new Date(timestamp);
    
    // Check if date is valid
    if (isNaN(date.getTime())) {
      console.error('[Date Formatting] Invalid timestamp:', timestamp);
      return {
        display: 'Invalid Date',
        raw: null,
        full: `Invalid: ${timestamp}`
      };
    }

    // Format for display (e.g., "Jan 15, 2025")
    const display = date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    });

    // Full timestamp for tooltip
    const full = date.toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      second: '2-digit',
      hour12: true
    });

    console.log('[Date Formatting] Formatted timestamp:', { timestamp, display, full });

    return {
      display,
      raw: timestamp,
      full
    };
  } catch (error) {
    console.error('[Date Formatting] Error formatting timestamp:', error, timestamp);
    return {
      display: 'Error',
      raw: null,
      full: `Error: ${timestamp}`
    };
  }
}

/**
 * Compare two timestamps for sorting
 * Handles null/undefined values by placing them at the end
 * 
 * @param a - First timestamp (ISO-8601 string or null)
 * @param b - Second timestamp (ISO-8601 string or null)
 * @returns Comparison result for sorting
 */
export function compareTimestamps(a: string | null, b: string | null): number {
  // Handle null/undefined - place at end
  if (!a && !b) return 0;
  if (!a) return 1;
  if (!b) return -1;

  try {
    const dateA = new Date(a).getTime();
    const dateB = new Date(b).getTime();
    
    // Handle invalid dates
    if (isNaN(dateA) && isNaN(dateB)) return 0;
    if (isNaN(dateA)) return 1;
    if (isNaN(dateB)) return -1;
    
    return dateA - dateB;
  } catch (error) {
    console.error('[Date Formatting] Error comparing timestamps:', error);
    return 0;
  }
}
