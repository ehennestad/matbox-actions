function runBeforeAfterTests(testFileList, outputFile, options)
% runBeforeAfterTests - Run a list of test files and save each result as JSON
%
%   runBeforeAfterTests(testFileList, outputFile) runs the test files named
%   in the text file testFileList, one path per line, relative to the
%   current folder, and writes one record per test to the JSON file
%   outputFile. A record holds the test's name, its file, its status
%   ("passed", "failed", "error" or "incomplete"), the diagnostics of each
%   failure or error, and the messages the test logged with testCase.log.
%
%   runBeforeAfterTests(..., "ExcludeTags", tags) leaves out the tests that
%   carry any of the given tags.
%
%   runBeforeAfterTests(..., "Label", label) stores a label, such as
%   "before" or "after", in the JSON file.
%
%   A file that is not a test file, such as a helper or a mock class, is
%   skipped. A test file whose suite cannot be built, for example because a
%   parameter calls a function that does not exist yet, gives one record
%   with status "error" and the file's path as its name.
%
%   The function does not throw when tests fail: the before/after report
%   compares the two runs, and the regular test workflow gates the pull
%   request.

    arguments
        testFileList (1,1) string
        outputFile (1,1) string
        options.ExcludeTags (1,:) string = string.empty
        options.Label (1,1) string = ""
    end

    testFiles = strtrim(string(splitlines(fileread(testFileList))));
    testFiles(testFiles == "") = [];

    runner = createRunner(); % local function

    records = {};
    for iFile = 1:numel(testFiles)
        testFile = testFiles(iFile);
        if ~isfile(testFile)
            continue
        end

        try
            suite = matlab.unittest.TestSuite.fromFile(char(testFile));
        catch exception
            if looksLikeTestFile(testFile) % local function
                records{end+1} = createSuiteErrorRecord(testFile, exception); %#ok<AGROW>
            end
            continue
        end

        for tag = options.ExcludeTags
            if ~isempty(suite)
                suite = suite.selectIf(~matlab.unittest.selectors.HasTag(tag));
            end
        end
        if isempty(suite)
            continue
        end

        fprintf('\n=== %s (%d tests) ===\n', testFile, numel(suite));
        results = runner.run(suite);
        for iResult = 1:numel(results)
            records{end+1} = createResultRecord(testFile, results(iResult)); %#ok<AGROW>
        end
    end

    report = struct( ...
        'label', char(options.Label), ...
        'matlab_release', char(version('-release')), ...
        'tests', {records});

    writeJson(outputFile, jsonencode(report)); % local function
    fprintf('\nWrote %d test records to %s\n', numel(records), outputFile);
end

function runner = createRunner()
    % Start from no plugins, so exactly one plugin records diagnostics
    runner = matlab.unittest.TestRunner.withNoPlugins();

    % Logged messages up to Detailed are recorded, so a test can print a
    % value into the report with testCase.log(...). Passing qualifications
    % are left out to keep the records small.
    runner.addPlugin(matlab.unittest.plugins.DiagnosticsRecordingPlugin( ...
        'IncludingPassingDiagnostics', false, ...
        'LoggingLevel', 'Detailed'));

    % Progress and failures in the workflow log
    runner.addPlugin(matlab.unittest.plugins.TestRunProgressPlugin.withVerbosity(2));
    try
        runner.addPlugin(matlab.unittest.plugins.DiagnosticsOutputPlugin());
    catch
        % Not available in this release; the JSON records keep the diagnostics
    end
end

function tf = looksLikeTestFile(testFile)
    try
        text = string(fileread(testFile));
    catch
        tf = false;
        return
    end
    tf = contains(text, "matlab.unittest.TestCase") ...
        || contains(text, "functiontests") ...
        || ~isempty(regexp(text, "methods\s*\([^)]*Test", "once"));
end

function record = createSuiteErrorRecord(testFile, exception)
    record = struct( ...
        'name', char(testFile), ...
        'file', char(testFile), ...
        'status', 'error', ...
        'duration', 0, ...
        'diagnostics', {{describeException(exception)}}, ...
        'logs', {{}});
end

function record = createResultRecord(testFile, result)
    diagnostics = {};
    logs = {};
    hasException = false;

    if isfield(result.Details, 'DiagnosticRecord')
        diagnosticRecords = result.Details.DiagnosticRecord;
        for iRecord = 1:numel(diagnosticRecords)
            diagnosticRecord = diagnosticRecords(iRecord);
            recordClass = class(diagnosticRecord);
            try
                if endsWith(recordClass, 'LoggedDiagnosticRecord')
                    logs{end+1} = loggedText(diagnosticRecord); %#ok<AGROW>
                elseif endsWith(recordClass, 'ExceptionDiagnosticRecord')
                    hasException = true;
                    diagnostics{end+1} = describeException(diagnosticRecord.Exception); %#ok<AGROW>
                else
                    diagnostics{end+1} = qualificationText(diagnosticRecord); %#ok<AGROW>
                end
            catch
                diagnostics{end+1} = char(diagnosticRecord.Report); %#ok<AGROW>
            end
        end
    end

    if result.Passed
        status = 'passed';
    elseif hasException
        status = 'error';
    elseif result.Failed
        status = 'failed';
    else
        status = 'incomplete';
    end

    record = struct( ...
        'name', char(result.Name), ...
        'file', char(testFile), ...
        'status', status, ...
        'duration', result.Duration, ...
        'diagnostics', {diagnostics}, ...
        'logs', {logs});
end

function text = loggedText(diagnosticRecord)
    text = '';
    if isprop(diagnosticRecord, 'LoggedDiagnosticResults')
        text = joinDiagnosticResults(diagnosticRecord.LoggedDiagnosticResults);
    end
    if isempty(strtrim(text))
        text = char(diagnosticRecord.Report);
    end
end

function text = qualificationText(diagnosticRecord)
    % The event ("verifyEqual failed.", "assertTrue failed.") comes first,
    % then the test's own diagnostic, then the framework's comparison,
    % which holds the actual and expected values.
    parts = string.empty;
    if isprop(diagnosticRecord, 'TestDiagnosticResults')
        parts(end+1) = joinDiagnosticResults(diagnosticRecord.TestDiagnosticResults);
    end
    if isprop(diagnosticRecord, 'FrameworkDiagnosticResults')
        parts(end+1) = joinDiagnosticResults(diagnosticRecord.FrameworkDiagnosticResults);
    end
    parts(strtrim(parts) == "") = [];

    if isempty(parts)
        text = char(diagnosticRecord.Report);
    else
        header = string(diagnosticRecord.Event);
        text = char(strjoin([header, parts], newline));
    end
end

function text = joinDiagnosticResults(diagnosticResults)
    texts = string.empty;
    for i = 1:numel(diagnosticResults)
        texts(end+1) = string(diagnosticResults(i).DiagnosticText); %#ok<AGROW>
    end
    texts(strtrim(texts) == "") = [];
    text = char(strjoin(texts, newline));
end

function text = describeException(exception)
    identifier = string(exception.identifier);
    message = string(exception.message);
    if identifier == ""
        text = char(message);
    else
        text = char(identifier + ": " + message);
    end
end

function writeJson(outputFile, jsonText)
    [fileId, message] = fopen(outputFile, 'w', 'n', 'UTF-8');
    assert(fileId ~= -1, 'MatBoxActions:BeforeAfter:CannotWrite', ...
        'Could not open %s for writing: %s', outputFile, message);
    closer = onCleanup(@() fclose(fileId));
    fprintf(fileId, '%s', jsonText);
end
