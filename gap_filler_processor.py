import pandas as pd
import numpy as np
from scipy import stats, interpolate
from scipy.interpolate import CubicSpline
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.impute import KNNImputer
import warnings
warnings.filterwarnings('ignore')

class GapFillerProcessor:
    """Advanced gap filling with ML methods"""
    
    def __init__(self, method='auto', max_gap_length=30, 
                 use_neighbors=True, seasonal_adjust=True,
                 ml_parameters=None):
        
        self.method = method
        self.max_gap_length = max_gap_length
        self.use_neighbors = use_neighbors
        self.seasonal_adjust = seasonal_adjust
        
        # ML parameters
        self.ml_params = ml_parameters or {
            'random_forest': {'n_estimators': 100, 'max_depth': 10},
            'gradient_boosting': {'n_estimators': 100, 'learning_rate': 0.1},
            'knn': {'n_neighbors': 5},
            'ridge': {'alpha': 1.0}
        }
        
        # Available methods
        self.methods = {
            'linear': self._linear_interpolation,
            'cubic': self._cubic_spline,
            'nearest': self._nearest_neighbor,
            'mean': self._mean_imputation,
            'median': self._median_imputation,
            'regression': self._regression_imputation,
            'knn': self._knn_imputation,
            'random_forest': self._random_forest_imputation,
            'gradient_boosting': self._gradient_boosting_imputation,
            'seasonal': self._seasonal_imputation,
            'hybrid': self._hybrid_imputation
        }
    
    def fill_gaps(self, df, station_correlations=None):
        """
        Fill gaps with intelligent method selection
        
        Args:
            df: DataFrame with gaps
            station_correlations: Pre-calculated correlations between stations
        
        Returns:
            Filled DataFrame and method report
        """
        if df.empty:
            return df, {}
        
        df_filled = df.copy()
        method_report = {}
        
        # Analyze gaps for each station
        for station in df['station_id'].unique():
            station_data = df_filled[df_filled['station_id'] == station].copy()
            station_data = station_data.sort_values('date')
            
            # Calculate missing percentage
            missing_pct = station_data['value'].isna().sum() / len(station_data) * 100
            
            # Select method
            if self.method == 'auto':
                method_name = self._select_method_automatically(missing_pct, len(station_data))
            else:
                method_name = self.method
            
            # Apply gap filling
            if method_name in self.methods:
                try:
                    filled_values = self.methods[method_name](
                        station_data['value'].values,
                        station_data,
                        station_correlations
                    )
                    
                    # Update only the gaps
                    is_gap = station_data['value'].isna()
                    station_data.loc[is_gap, 'value'] = filled_values[is_gap]
                    
                    # Update main dataframe
                    df_filled.loc[station_data.index, 'value'] = station_data['value']
                    
                    method_report[station] = {
                        'method': method_name,
                        'missing_before': int(is_gap.sum()),
                        'missing_after': int(station_data['value'].isna().sum()),
                        'missing_percentage': round(missing_pct, 2)
                    }
                    
                except Exception as e:
                    print(f"Error processing station {station}: {e}")
                    method_report[station] = {
                        'method': 'failed',
                        'error': str(e),
                        'missing_before': int(station_data['value'].isna().sum()),
                        'missing_after': int(station_data['value'].isna().sum())
                    }
        
        return df_filled, method_report
    
    def _select_method_automatically(self, missing_pct, data_length):
        """Intelligent method selection based on data characteristics"""
        
        if missing_pct < 5:
            if data_length > 100:
                return 'cubic'
            else:
                return 'linear'
        
        elif missing_pct < 15:
            if data_length > 500:
                return 'regression'
            else:
                return 'knn'
        
        elif missing_pct < 30:
            if self.use_neighbors:
                return 'random_forest'
            else:
                return 'gradient_boosting'
        
        elif missing_pct < 50:
            return 'hybrid'
        
        else:
            return 'seasonal'
    
    def _linear_interpolation(self, values, full_data=None, correlations=None):
        """Linear interpolation with gap length limit"""
        series = pd.Series(values)
        
        # Identify gaps
        is_gap = series.isna()
        gap_groups = (is_gap != is_gap.shift()).cumsum()
        
        filled = series.copy()
        
        for gap_id in gap_groups[is_gap].unique():
            gap_indices = series[gap_groups == gap_id].index
            gap_length = len(gap_indices)
            
            if gap_length <= self.max_gap_length:
                # Fill this gap
                start_idx = max(0, gap_indices[0] - 1)
                end_idx = min(len(series) - 1, gap_indices[-1] + 1)
                
                if start_idx >= 0 and end_idx < len(series):
                    filled.iloc[gap_indices] = np.interp(
                        gap_indices,
                        [start_idx, end_idx],
                        [filled.iloc[start_idx], filled.iloc[end_idx]]
                    )
        
        return filled.values
    
    def _cubic_spline(self, values, full_data=None, correlations=None):
        """Cubic spline interpolation"""
        series = pd.Series(values)
        valid_mask = ~np.isnan(values)
        
        if valid_mask.sum() < 4:
            return self._linear_interpolation(values, full_data, correlations)
        
        try:
            x = np.arange(len(values))
            cs = CubicSpline(x[valid_mask], values[valid_mask])
            filled = cs(x)
            
            # Ensure no negative values for hydrological data
            filled[filled < 0] = 0
            
            return filled
        except:
            return self._linear_interpolation(values, full_data, correlations)
    
    def _nearest_neighbor(self, values, full_data=None, correlations=None):
        """Nearest neighbor interpolation"""
        series = pd.Series(values)
        return series.interpolate(method='nearest', limit_direction='both').values
    
    def _mean_imputation(self, values, full_data=None, correlations=None):
        """Mean imputation with seasonal adjustment"""
        if self.seasonal_adjust and full_data is not None:
            # Seasonal mean
            full_df = pd.DataFrame({
                'value': values,
                'month': full_data['date'].dt.month if 'date' in full_data.columns else 1
            })
            
            monthly_means = full_df.groupby('month')['value'].mean()
            
            filled = values.copy()
            for i, (val, month) in enumerate(zip(values, full_df['month'])):
                if np.isnan(val):
                    filled[i] = monthly_means.get(month, np.nanmean(values[~np.isnan(values)]))
            
            # Fill any remaining NaNs with overall mean
            overall_mean = np.nanmean(values)
            filled[np.isnan(filled)] = overall_mean
            
            return filled
        else:
            # Simple mean imputation
            mean_val = np.nanmean(values)
            filled = values.copy()
            filled[np.isnan(filled)] = mean_val
            return filled
    
    def _median_imputation(self, values, full_data=None, correlations=None):
        """Median imputation"""
        median_val = np.nanmedian(values)
        filled = values.copy()
        filled[np.isnan(filled)] = median_val
        return filled
    
    def _regression_imputation(self, values, full_data=None, correlations=None):
        """Regression imputation with temporal features"""
        if full_data is None or len(full_data) < 10:
            return self._mean_imputation(values, full_data, correlations)
        
        # Create features
        X = np.arange(len(values)).reshape(-1, 1)
        y = values.copy()
        
        valid_mask = ~np.isnan(y)
        
        if valid_mask.sum() < 5:
            return self._mean_imputation(values, full_data, correlations)
        
        # Add temporal features
        if 'date' in full_data.columns:
            X = np.column_stack([
                X,
                full_data['date'].dt.dayofyear.values,
                full_data['date'].dt.month.values,
                full_data['date'].dt.day.values
            ])
        
        # Train model
        model = Ridge(alpha=self.ml_params['ridge']['alpha'])
        model.fit(X[valid_mask], y[valid_mask])
        
        # Predict all values
        y_pred = model.predict(X)
        
        # Fill gaps
        filled = y.copy()
        filled[~valid_mask] = y_pred[~valid_mask]
        
        # Ensure non-negative
        filled[filled < 0] = 0
        
        return filled
    
    def _knn_imputation(self, values, full_data=None, correlations=None):
        """K-Nearest Neighbors imputation"""
        if full_data is None or len(full_data) < 10:
            return self._mean_imputation(values, full_data, correlations)
        
        # Create feature matrix
        X = np.arange(len(values)).reshape(-1, 1)
        
        if 'date' in full_data.columns:
            X = np.column_stack([
                X,
                full_data['date'].dt.dayofyear.values,
                np.sin(2 * np.pi * full_data['date'].dt.dayofyear.values / 365),
                np.cos(2 * np.pi * full_data['date'].dt.dayofyear.values / 365)
            ])
        
        y = values.copy()
        valid_mask = ~np.isnan(y)
        
        if valid_mask.sum() < self.ml_params['knn']['n_neighbors']:
            return self._mean_imputation(values, full_data, correlations)
        
        # Use KNN imputer
        imputer = KNNImputer(n_neighbors=min(self.ml_params['knn']['n_neighbors'], valid_mask.sum()))
        
        # Combine features and target for imputation
        Xy = np.column_stack([X, y.reshape(-1, 1)])
        Xy_filled = imputer.fit_transform(Xy)
        
        # Extract filled values
        filled = Xy_filled[:, -1]
        
        return filled
    
    def _random_forest_imputation(self, values, full_data=None, correlations=None):
        """Random Forest imputation"""
        if full_data is None or len(full_data) < 50:
            return self._knn_imputation(values, full_data, correlations)
        
        # Create comprehensive features
        features = []
        
        # Temporal features
        if 'date' in full_data.columns:
            date = full_data['date']
            features.extend([
                np.arange(len(values)),
                date.dt.dayofyear.values,
                date.dt.month.values,
                np.sin(2 * np.pi * date.dt.dayofyear.values / 365),
                np.cos(2 * np.pi * date.dt.dayofyear.values / 365),
                date.dt.day.values
            ])
        
        # Lag features
        if len(values) > 7:
            for lag in [1, 2, 3, 7]:
                lag_feature = np.roll(values, lag)
                lag_feature[:lag] = np.nan
                features.append(lag_feature)
        
        # Rolling statistics
        if len(values) > 30:
            window = 7
            rolling_mean = pd.Series(values).rolling(window=window, min_periods=1).mean().values
            rolling_std = pd.Series(values).rolling(window=window, min_periods=1).std().values
            features.extend([rolling_mean, rolling_std])
        
        # Combine features
        X = np.column_stack(features) if features else np.arange(len(values)).reshape(-1, 1)
        y = values.copy()
        
        valid_mask = ~np.isnan(y)
        
        if valid_mask.sum() < 20:
            return self._knn_imputation(values, full_data, correlations)
        
        # Train Random Forest
        rf = RandomForestRegressor(
            n_estimators=self.ml_params['random_forest']['n_estimators'],
            max_depth=self.ml_params['random_forest']['max_depth'],
            random_state=42,
            n_jobs=-1
        )
        
        rf.fit(X[valid_mask], y[valid_mask])
        
        # Predict all values
        y_pred = rf.predict(X)
        
        # Fill gaps
        filled = y.copy()
        filled[~valid_mask] = y_pred[~valid_mask]
        filled[filled < 0] = 0
        
        return filled
    
    def _gradient_boosting_imputation(self, values, full_data=None, correlations=None):
        """Gradient Boosting imputation"""
        if full_data is None or len(full_data) < 50:
            return self._random_forest_imputation(values, full_data, correlations)
        
        # Similar feature engineering as RF
        features = []
        
        if 'date' in full_data.columns:
            date = full_data['date']
            features.extend([
                np.arange(len(values)),
                date.dt.dayofyear.values,
                np.sin(2 * np.pi * date.dt.dayofyear.values / 365),
                np.cos(2 * np.pi * date.dt.dayofyear.values / 365)
            ])
        
        X = np.column_stack(features) if features else np.arange(len(values)).reshape(-1, 1)
        y = values.copy()
        
        valid_mask = ~np.isnan(y)
        
        if valid_mask.sum() < 20:
            return self._random_forest_imputation(values, full_data, correlations)
        
        # Train Gradient Boosting
        gb = GradientBoostingRegressor(
            n_estimators=self.ml_params['gradient_boosting']['n_estimators'],
            learning_rate=self.ml_params['gradient_boosting']['learning_rate'],
            random_state=42
        )
        
        gb.fit(X[valid_mask], y[valid_mask])
        
        # Predict
        y_pred = gb.predict(X)
        
        filled = y.copy()
        filled[~valid_mask] = y_pred[~valid_mask]
        filled[filled < 0] = 0
        
        return filled
    
    def _seasonal_imputation(self, values, full_data=None, correlations=None):
        """Seasonal pattern-based imputation"""
        if full_data is None or 'date' not in full_data.columns:
            return self._mean_imputation(values, full_data, correlations)
        
        date = full_data['date']
        day_of_year = date.dt.dayofyear.values
        month = date.dt.month.values
        day = date.dt.day.values
        
        filled = values.copy()
        
        for i, val in enumerate(values):
            if np.isnan(val):
                # Find similar dates (same month and day)
                same_month_day = (month == month[i]) & (day == day[i])
                similar_values = values[same_month_day]
                
                if np.sum(~np.isnan(similar_values)) > 0:
                    filled[i] = np.nanmean(similar_values)
                else:
                    # Fallback to monthly average
                    same_month = month == month[i]
                    monthly_values = values[same_month]
                    if np.sum(~np.isnan(monthly_values)) > 0:
                        filled[i] = np.nanmean(monthly_values)
                    else:
                        # Final fallback to overall mean
                        filled[i] = np.nanmean(values)
        
        return filled
    
    def _hybrid_imputation(self, values, full_data=None, correlations=None):
        """Hybrid method combining multiple techniques"""
        # Try RF first
        try:
            rf_filled = self._random_forest_imputation(values, full_data, correlations)
        except:
            rf_filled = values.copy()
        
        # Try seasonal
        try:
            seasonal_filled = self._seasonal_imputation(values, full_data, correlations)
        except:
            seasonal_filled = values.copy()
        
        # Combine results (weighted average)
        filled = values.copy()
        is_gap = np.isnan(values)
        
        if np.sum(is_gap) > 0:
            # Use RF for large gaps, seasonal for small gaps
            gap_lengths = self._calculate_gap_lengths(is_gap)
            
            for i in np.where(is_gap)[0]:
                if gap_lengths[i] <= 7:
                    # Small gap: trust seasonal more
                    filled[i] = 0.3 * rf_filled[i] + 0.7 * seasonal_filled[i]
                else:
                    # Large gap: trust RF more
                    filled[i] = 0.7 * rf_filled[i] + 0.3 * seasonal_filled[i]
        
        return filled
    
    def _calculate_gap_lengths(self, is_gap_array):
        """Calculate length of each gap"""
        gap_lengths = np.zeros_like(is_gap_array, dtype=float)
        
        i = 0
        while i < len(is_gap_array):
            if is_gap_array[i]:
                # Start of a gap
                gap_start = i
                while i < len(is_gap_array) and is_gap_array[i]:
                    i += 1
                gap_end = i
                gap_length = gap_end - gap_start
                
                # Assign length to all positions in the gap
                gap_lengths[gap_start:gap_end] = gap_length
            else:
                gap_lengths[i] = 0
                i += 1
        
        return gap_lengths
    
    def calculate_station_correlations(self, df):
        """Calculate correlations between stations"""
        if df.empty or df['station_id'].nunique() < 2:
            return {}
        
        # Pivot to wide format
        pivot_df = df.pivot_table(
            index='date',
            columns='station_id',
            values='value'
        )
        
        # Calculate correlation matrix
        corr_matrix = pivot_df.corr()
        
        # Convert to dictionary
        correlations = {}
        stations = corr_matrix.columns
        
        for i, station1 in enumerate(stations):
            correlations[station1] = {}
            for j, station2 in enumerate(stations):
                if i != j:
                    correlations[station1][station2] = corr_matrix.iloc[i, j]
        
        return correlations